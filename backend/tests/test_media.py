import hashlib
import math
import struct
import wave
from pathlib import Path

import pytest
from PIL import Image

from app.core.config import Settings
from app.schemas import AnalysisOptions
from app.services.media import (
    MediaError,
    ffmpeg_binary,
    hash_file,
    inspect_media,
    preprocess_video,
    run_tool,
)


def test_image_content_not_extension(tmp_path, settings, image_bytes):
    path = tmp_path / "totally-not-an-image.exe"
    path.write_bytes(image_bytes)
    media = inspect_media(path, settings)
    assert media.modality == "image"
    assert media.mime_type == "image/png"
    assert media.sha256 == hashlib.sha256(image_bytes).hexdigest() == hash_file(path)
    assert media.metadata["width"] == 96


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"<script>alert(1)</script>",
        b"\x89PNG\r\n\x1a\nBAD",
        b"#EXTM3U\nhttps://localhost/private",
    ],
)
def test_reject_invalid_media(tmp_path, settings, payload):
    path = tmp_path / "innocent.png"
    path.write_bytes(payload)
    with pytest.raises(MediaError):
        inspect_media(path, settings)


def test_pixel_and_upload_limits(tmp_path, image_bytes):
    path = tmp_path / "image"
    path.write_bytes(image_bytes)
    with pytest.raises(MediaError, match="pixel"):
        inspect_media(path, Settings(max_pixels=100, data_dir=tmp_path, _env_file=None))
    path.write_bytes(b"x" * (1024 * 1024 + 1))
    with pytest.raises(MediaError, match="size"):
        inspect_media(path, Settings(max_upload_mb=1, data_dir=tmp_path, _env_file=None))


def test_animated_image_rejected(tmp_path, settings):
    path = tmp_path / "animated.png"
    frames = [Image.new("RGB", (10, 10), color) for color in ("red", "blue")]
    frames[0].save(path, save_all=True, append_images=frames[1:])
    with pytest.raises(MediaError, match="Animated"):
        inspect_media(path, settings)


def make_wav(path: Path, seconds=0.2):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        stream.writeframes(
            b"".join(
                struct.pack("<h", int(5000 * math.sin(i * 0.2)))
                for i in range(int(16000 * seconds))
            )
        )


def test_audio_metadata_and_duration(tmp_path, settings):
    path = tmp_path / "sample"
    make_wav(path)
    media = inspect_media(path, settings)
    assert media.modality == "audio"
    assert media.metadata["sample_rate"] == 16000
    assert media.metadata["channels"] == 1
    assert media.metadata["duration_seconds"] == pytest.approx(0.2, abs=0.02)
    limited = settings.model_copy(update={"max_duration_seconds": 0.1})
    with pytest.raises(MediaError, match="duration"):
        inspect_media(path, limited)


def test_real_video_metadata_sampling_and_audio(tmp_path, settings):
    binary = ffmpeg_binary(settings)
    assert binary, "Declared imageio-ffmpeg dependency must provide FFmpeg"
    path = tmp_path / "clip.mp4"
    result = run_tool(
        [
            binary,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:s=96x64:r=5:d=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2",
            "-c:v",
            "mpeg4",
            "-c:a",
            "aac",
            "-shortest",
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0, result.stderr
    media = inspect_media(path, settings)
    assert media.modality == "video"
    assert media.metadata["width"] == 96
    history = preprocess_video(
        path, media, AnalysisOptions(max_frames=2, frame_interval_seconds=1), settings
    )
    frames = [item for item in history if item["operation"] == "representative_frame"]
    assert [item["timestamp_seconds"] for item in frames] == pytest.approx([0, 1], abs=0.2)
    assert all(item["timestamp_basis"] == "decoded frame presentation timestamp" for item in frames)
    assert any(
        item["operation"] == "representative_frame" and item.get("derived_asset_hash")
        for item in history
    )
    assert any(
        item["operation"] == "audio_extraction" and item.get("derived_asset_hash")
        for item in history
    )
    assert all(
        item["source_asset_hash"] == media.sha256 for item in history if "source_asset_hash" in item
    )


def test_subprocess_timeout(settings):
    import sys

    limited = settings.model_copy(update={"subprocess_timeout_seconds": 0.05})
    with pytest.raises(MediaError, match="time limit"):
        run_tool([sys.executable, "-c", "import time;time.sleep(2)"], limited)


def test_cleanup_refuses_storage_root_and_traversal(tmp_path):
    from app.services.storage import remove_asset_directory

    root = tmp_path / "assets"
    root.mkdir()
    other = tmp_path / "unrelated"
    other.mkdir()
    marker = other / "keep.txt"
    marker.write_text("keep")
    for target in (root, other, root / ".." / "unrelated"):
        with pytest.raises(ValueError, match="outside"):
            remove_asset_directory(root, target)
    assert marker.read_text() == "keep"
    asset = root / "one-asset"
    asset.mkdir()
    remove_asset_directory(root, asset)
    assert not asset.exists()


def test_mp3_with_album_art_remains_audio(tmp_path, settings):
    binary = ffmpeg_binary(settings)
    audio = tmp_path / "source.wav"
    make_wav(audio, seconds=1)
    cover = tmp_path / "cover.png"
    Image.new("RGB", (32, 32), "cyan").save(cover)
    path = tmp_path / "album.mp3"
    result = run_tool(
        [
            binary,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(audio),
            "-i",
            str(cover),
            "-map",
            "0:a",
            "-map",
            "1:v",
            "-c:a",
            "libmp3lame",
            "-c:v",
            "png",
            "-id3v2_version",
            "3",
            "-disposition:v",
            "attached_pic",
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0, result.stderr
    media = inspect_media(path, settings)
    assert media.modality == "audio"
    assert media.mime_type == "audio/mpeg"


@pytest.mark.parametrize("format,mime", [("JPEG", "image/jpeg"), ("WEBP", "image/webp")])
def test_supported_image_formats(tmp_path, settings, format, mime):
    path = tmp_path / "media"
    Image.new("RGB", (32, 24), "blue").save(path, format=format)
    media = inspect_media(path, settings)
    assert media.mime_type == mime
    assert media.metadata["height"] == 24


@pytest.mark.parametrize(
    "codec,extension,mime",
    [
        ("flac", ".flac", "audio/flac"),
        ("aac", ".aac", "audio/aac"),
        ("libopus", ".opus", "audio/ogg"),
    ],
)
def test_supported_audio_formats(tmp_path, settings, codec, extension, mime):
    audio = tmp_path / "source.wav"
    make_wav(audio)
    path = tmp_path / ("encoded" + extension)
    binary = ffmpeg_binary(settings)
    result = run_tool(
        [
            binary,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(audio),
            "-c:a",
            codec,
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0, result.stderr
    media = inspect_media(path, settings)
    assert media.modality == "audio"
    assert media.mime_type == mime
    assert 0 < media.metadata["duration_seconds"] < 1


@pytest.mark.parametrize(
    "codec,extension,mime",
    [
        ("libx264", ".mov", "video/quicktime"),
        ("libvpx-vp9", ".webm", "video/webm"),
    ],
)
def test_supported_video_containers(tmp_path, settings, codec, extension, mime):
    path = tmp_path / ("encoded" + extension)
    binary = ffmpeg_binary(settings)
    result = run_tool(
        [
            binary,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=navy:s=96x64:r=5:d=0.4",
            "-c:v",
            codec,
            "-threads",
            "1",
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0, result.stderr
    media = inspect_media(path, settings)
    assert media.modality == "video"
    assert media.mime_type == mime


def test_surround_audio_channel_count(tmp_path, settings):
    path = tmp_path / "surround.flac"
    binary = ffmpeg_binary(settings)
    result = run_tool(
        [
            binary,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=16000:cl=5.1",
            "-t",
            "0.2",
            "-c:a",
            "flac",
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0, result.stderr
    media = inspect_media(path, settings)
    assert media.metadata["channels"] == 6


def test_subprocess_output_is_bounded(settings):
    import sys

    with pytest.raises(MediaError, match="output exceeded"):
        run_tool(
            [sys.executable, "-c", "import sys; sys.stdout.write('x'*(5*1024*1024))"], settings
        )
