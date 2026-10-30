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
