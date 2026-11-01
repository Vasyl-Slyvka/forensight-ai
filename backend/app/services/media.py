import hashlib
import json
import math
import re
import shutil
import subprocess
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import IO, Any

from PIL import Image, UnidentifiedImageError

from app.core.config import Settings
from app.schemas import AnalysisOptions, MediaAsset

IMAGE_MIMES = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


class MediaError(ValueError):
    pass


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ffmpeg_binary(settings: Settings) -> str | None:
    if settings.ffmpeg_path:
        return settings.ffmpeg_path
    system = shutil.which("ffmpeg")
    if system:
        return system
    try:
        import imageio_ffmpeg

        return str(imageio_ffmpeg.get_ffmpeg_exe())
    except (ImportError, RuntimeError):
        return None


def run_tool(args: list[str], settings: Settings) -> subprocess.CompletedProcess[str]:
    try:
        process = subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError as exc:
        raise MediaError("Required media processing executable is unavailable") from exc
    assert process.stdout is not None and process.stderr is not None

    def capture(stream: IO[bytes]) -> str:
        payload = bytearray()
        while block := stream.read(65536):
            payload.extend(block)
            if len(payload) > 4 * 1024 * 1024:
                try:
                    process.kill()
                except OSError:
                    pass
                raise MediaError("Media subprocess output exceeded the safety limit")
        return payload.decode("utf-8", errors="replace")

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            stdout = pool.submit(capture, process.stdout)
            stderr = pool.submit(capture, process.stderr)
            try:
                returncode = process.wait(timeout=settings.subprocess_timeout_seconds)
            except subprocess.TimeoutExpired as exc:
                process.kill()
                process.wait()
                raise MediaError("Media processing exceeded the subprocess time limit") from exc
            return subprocess.CompletedProcess(args, returncode, stdout.result(), stderr.result())
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdout.close()
        process.stderr.close()


def _av_signature(head: bytes) -> bool:
    return (
        head.startswith((b"fLaC", b"OggS", b"ID3", b"\x1aE\xdf\xa3"))
        or head[:4] == b"RIFF"
        and head[8:12] == b"WAVE"
        or head[4:8] in {b"ftyp", b"moov", b"mdat", b"wide"}
        or len(head) > 1
        and head[0] == 255
        and head[1] & 0xE0 == 0xE0
    )


def _finite_number(value: Any, default: float = 0) -> float:
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (ValueError, TypeError):
        return default


def _rate(value: str) -> float:
    parts = value.split("/")
    return (
        _finite_number(parts[0]) / (_finite_number(parts[1], 1) or 1)
        if len(parts) == 2
        else _finite_number(value)
    )


def _channel_count(layout: str) -> int | None:
    named = {"mono": 1, "stereo": 2, "quad": 4, "hexagonal": 6, "octagonal": 8}
    if layout in named:
        return named[layout]
    numbered = re.match(r"^(\d+(?:\.\d+)+)", layout)
    if numbered:
        return sum(int(part) for part in numbered[1].split("."))
    count = re.match(r"^(\d+) channels?", layout)
    return int(count[1]) if count else None


def _probe_av(path: Path, settings: Settings) -> dict[str, Any]:
    probe = settings.ffprobe_path or shutil.which("ffprobe")
    if probe:
        result = run_tool(
            [
                probe,
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-max_alloc",
                "67108864",
                "-show_entries",
                "format=format_name,duration,start_time:stream=index,codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels,duration,start_time:stream_disposition=attached_pic",
                "-of",
                "json",
                str(path),
            ],
            settings,
        )
        if result.returncode != 0:
            raise MediaError("Corrupted or unsupported media container")
        try:
            raw = json.loads(result.stdout)
            return {
                "format": raw.get("format", {}),
                "streams": raw.get("streams", []),
                "probe": "ffprobe",
            }
        except (ValueError, TypeError) as exc:
            raise MediaError("Invalid media probe output") from exc
    binary = ffmpeg_binary(settings)
    if not binary:
        raise MediaError("Audio/video inspection requires FFmpeg; install it or imageio-ffmpeg")
    result = run_tool(
        [
            binary,
            "-hide_banner",
            "-nostdin",
            "-protocol_whitelist",
            "file,pipe",
            "-max_alloc",
            "67108864",
            "-i",
            str(path),
        ],
        settings,
    )
    # Bundled FFmpeg supports inspecting streams even without a standalone ffprobe.
    output = result.stderr
    duration = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", output)
    container = re.search(r"Input #0, ([^,]+(?:,[^,]+)*?), from", output)
    streams: list[dict[str, Any]] = []
    for line in output.splitlines():
        if "Stream #" not in line:
            continue
        stream_match = re.search(r"Stream #0:(\d+)", line)
        stream_index = int(stream_match[1]) if stream_match else len(streams)
        audio = re.search(r"Audio: ([\w]+).*?(\d+) Hz, ([^,]+)", line)
        video = re.search(r"Video: ([\w]+).*?, ([1-9]\d{0,5})x([1-9]\d{0,5})(?=,| \[| \(|$)", line)
        if audio:
            channel_text = audio[3].strip()
            streams.append(
                {
                    "codec_type": "audio",
                    "index": stream_index,
                    "codec_name": audio[1],
                    "sample_rate": int(audio[2]),
                    "channels": _channel_count(channel_text),
                    "channel_layout": channel_text,
                }
            )
        if video and "attached pic" not in line.lower():
            fps = re.search(r"([\d.]+) fps", line)
            streams.append(
                {
                    "codec_type": "video",
                    "index": stream_index,
                    "codec_name": video[1],
                    "width": int(video[2]),
                    "height": int(video[3]),
                    "avg_frame_rate": fps[1] if fps else "0",
                }
            )
    if not duration or not streams or not container:
        raise MediaError("Corrupted or unsupported media, or duration is not bounded")
    seconds = int(duration[1]) * 3600 + int(duration[2]) * 60 + float(duration[3])
    return {
        "format": {"format_name": container[1], "duration": seconds},
        "streams": streams,
        "probe": "ffmpeg header inspection (ffprobe unavailable)",
        "probe_limitations": ["Detailed per-stream start times require ffprobe."],
    }


def inspect_media(path: Path, settings: Settings) -> MediaAsset:
    size = path.stat().st_size
    if not size or size > settings.max_upload_mb * 1024 * 1024:
        raise MediaError("Empty file or upload size limit exceeded")
    with path.open("rb") as stream:
        head = stream.read(64)
    metadata: dict[str, Any]
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path, formats=list(IMAGE_MIMES)) as image:
                if image.format not in IMAGE_MIMES:
                    raise MediaError("Only PNG, JPEG and WebP images are supported")
                if image.width * image.height > settings.max_pixels:
                    raise MediaError("Image pixel limit exceeded")
                if getattr(image, "n_frames", 1) > 1:
                    raise MediaError("Animated images are unsupported; submit a video instead")
                metadata = {
                    "width": image.width,
                    "height": image.height,
                    "color_mode": image.mode,
                    "format": image.format,
                    "metadata_keys": sorted(str(k) for k in image.info)[:80],
                }
                exif = image.getexif()
                # Avoid storing GPS, serial numbers, user comments, or thumbnail payloads.
                metadata["exif"] = {
                    str(k): str(exif[k])[:240] for k in (271, 272, 305, 306, 36867) if k in exif
                }
                mime = IMAGE_MIMES[image.format]
            # getexif() can load PNG data; verify needs a newly opened stream.
            with Image.open(path, formats=list(IMAGE_MIMES)) as verification:
                verification.verify()
            with Image.open(path, formats=list(IMAGE_MIMES)) as decoded:
                decoded.load()
        return MediaAsset(
            modality="image",
            mime_type=mime,
            size_bytes=size,
            sha256=hash_file(path),
            metadata=metadata,
        )
    except MediaError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise MediaError("Image decompression limit exceeded") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        if (
            head.startswith((b"\x89PNG", b"\xff\xd8\xff"))
            or head[:4] == b"RIFF"
            and head[8:12] == b"WEBP"
        ):
            raise MediaError("Corrupted image") from exc
    if not _av_signature(head):
        raise MediaError(
            "Unsupported content signature; filenames and MIME headers are not trusted"
        )
    metadata = _probe_av(path, settings)
    streams = metadata["streams"]
    if len(streams) > 16:
        raise MediaError("Media stream count exceeds the processing limit")
    video = next(
        (
            s
            for s in streams
            if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if audio:
        sample_rate = _finite_number(audio.get("sample_rate"))
        channel_count = _finite_number(audio.get("channels"))
        if sample_rate > 384000 or channel_count > 32:
            raise MediaError("Audio sample rate or channel count exceeds processing limits")
    if head.startswith(b"\x1aE\xdf\xa3") and b"webm" not in head:
        raise MediaError("Only WebM is supported among EBML video containers")
    if head.startswith(b"OggS") and audio and audio.get("codec_name") != "opus":
        raise MediaError("Only Opus is supported in Ogg audio containers")
    duration = max(
        [_finite_number(metadata["format"].get("duration"))]
        + [_finite_number(s.get("duration")) for s in streams]
    )
    if not 0 < duration <= settings.max_duration_seconds:
        raise MediaError("Media duration is unavailable or exceeds the configured limit")
    metadata["duration_seconds"] = duration
    if video:
        width, height = int(video.get("width", 0)), int(video.get("height", 0))
        if width <= 0 or height <= 0 or width * height > settings.max_pixels:
            raise MediaError("Video dimensions are missing or exceed the pixel limit")
        metadata.update(
            width=width, height=height, fps=_rate(str(video.get("avg_frame_rate", "0")))
        )
        metadata["video_stream_index"] = video.get("index", 0)
    if not audio and not video:
        raise MediaError("No supported audio or video stream")
    container = str(metadata["format"].get("format_name", ""))
    if video:
        if not any(name in container.split(",") for name in ("mov", "mp4", "webm", "matroska")):
            raise MediaError("Supported video containers: MP4, MOV and WebM")
        mime = (
            "video/webm"
            if "webm" in container
            else "video/quicktime"
            if head[8:12] == b"qt  " or head[4:8] in {b"moov", b"mdat", b"wide"}
            else "video/mp4"
        )
        if head[4:8] == b"ftyp":
            metadata["container_brand"] = head[8:12].decode("ascii", errors="replace")
    else:
        mime = next(
            (
                mime
                for key, mime in {
                    "wav": "audio/wav",
                    "flac": "audio/flac",
                    "mp3": "audio/mpeg",
                    "aac": "audio/aac",
                    "ogg": "audio/ogg",
                    "mov": "audio/mp4",
                }.items()
                if key in container
            ),
            "",
        )
        if not mime:
            raise MediaError("Unsupported audio container")
        assert audio is not None
        metadata.update(
            sample_rate=int(audio.get("sample_rate", 0)), channels=audio.get("channels")
        )
    binary = ffmpeg_binary(settings)
    if not binary:
        raise MediaError("FFmpeg is required to validate audio/video decoding")
    decode_result = run_tool(
        [
            binary,
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-xerror",
            "-threads",
            "1",
            "-protocol_whitelist",
            "file,pipe",
            "-max_alloc",
            "67108864",
            "-i",
            str(path),
            *(["-map", f"0:{video.get('index', 0)}"] if video else []),
            "-map",
            "0:a:0?",
            "-t",
            "1",
            "-threads",
            "1",
            "-f",
            "null",
            "-",
        ],
        settings,
    )
    if decode_result.returncode != 0:
        raise MediaError("Media failed the bounded decoding check")
    metadata["decode_validation"] = (
        "First second decoded successfully; full-file integrity is not guaranteed."
    )
    return MediaAsset(
        modality="video" if video else "audio",
        mime_type=mime,
        size_bytes=size,
        sha256=hash_file(path),
        metadata=metadata,
    )


def preprocess_video(
    path: Path, media: MediaAsset, options: AnalysisOptions, settings: Settings
) -> list[dict[str, Any]]:
    binary = ffmpeg_binary(settings)
    if media.modality != "video" or not binary:
        return []
    derived = path.parent / "derived"
    derived.mkdir(exist_ok=True)
    history: list[dict[str, Any]] = []
    duration = float(media.metadata["duration_seconds"])
    # Evenly cover the duration when the requested rate would exceed the frame cap.
    interval = max(options.frame_interval_seconds, duration / options.max_frames)
    for index in range(min(options.max_frames, math.ceil(duration / interval))):
        timestamp = index * interval
        output = derived / f"frame-{index:03d}.jpg"
        result = run_tool(
            [
                binary,
                "-hide_banner",
                "-loglevel",
                "info",
                "-nostdin",
                "-y",
                "-threads",
                "1",
                "-protocol_whitelist",
                "file,pipe",
                "-max_alloc",
                "67108864",
                "-copyts",
                "-ss",
                str(timestamp),
                "-i",
                str(path),
                "-map",
                f"0:{media.metadata.get('video_stream_index', 0)}",
                "-frames:v",
                "1",
                "-vf",
                "scale=1024:1024:force_original_aspect_ratio=decrease,showinfo",
                "-threads",
                "1",
                str(output),
            ],
            settings,
        )
        if result.returncode == 0 and output.exists():
            pts = re.search(r"n:\s*0\s+pts:.*?pts_time:([-\d.eE+]+)", result.stderr)
            actual_timestamp = _finite_number(pts[1], timestamp) if pts else timestamp
            history.append(
                {
                    "operation": "representative_frame",
                    "timestamp_seconds": actual_timestamp,
                    "requested_timestamp_seconds": timestamp,
                    "timestamp_basis": "decoded frame presentation timestamp"
                    if pts
                    else "requested seek position; decoded PTS unavailable",
                    "source_asset_hash": media.sha256,
                    "derived_asset_hash": hash_file(output),
                    "resolution_limit": 1024,
                    "asset_id": output.name,
                    "limitation": "Isolated frames are not temporal deepfake detection.",
                }
            )
        else:
            history.append(
                {
                    "operation": "representative_frame",
                    "timestamp_seconds": timestamp,
                    "error": "Frame extraction failed",
                }
            )
    if any(s.get("codec_type") == "audio" for s in media.metadata.get("streams", [])):
        output = derived / "audio.wav"
        result = run_tool(
            [
                binary,
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostdin",
                "-y",
                "-threads",
                "1",
                "-protocol_whitelist",
                "file,pipe",
                "-max_alloc",
                "67108864",
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-t",
                str(duration),
                str(output),
            ],
            settings,
        )
        if result.returncode == 0 and output.exists():
            history.append(
                {
                    "operation": "audio_extraction",
                    "source_asset_hash": media.sha256,
                    "derived_asset_hash": hash_file(output),
                    "asset_id": output.name,
                    "sample_rate": 16000,
                    "channels": 1,
                    "limitation": "Resampling can degrade watermarks; provenance checks use the original.",
                }
            )
        else:
            history.append({"operation": "audio_extraction", "error": "Audio extraction failed"})
    return history
