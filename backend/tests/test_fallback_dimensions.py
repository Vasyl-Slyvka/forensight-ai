from subprocess import CompletedProcess

import pytest

from app.services import media as module
from app.services.media import MediaError, ffmpeg_binary, inspect_media, run_tool


@pytest.mark.parametrize("width,height", [(8, 8), (8, 64), (64, 8), (1920, 1080)])
def test_real_fallback_dimensions(tmp_path, settings, monkeypatch, width, height):
    path = tmp_path / "tiny.mp4"
    binary = ffmpeg_binary(settings)
    result = run_tool(
        [
            binary,
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=s={width}x{height}:r=1:d=1",
            "-c:v",
            "mpeg4",
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0
    monkeypatch.setattr(module.shutil, "which", lambda _: None)
    media = inspect_media(path, settings)
    assert (media.metadata["width"], media.metadata["height"]) == (width, height)
    assert "ffmpeg header" in media.metadata["probe"]
    limited = settings.model_copy(update={"max_pixels": width * height - 1})
    with pytest.raises(MediaError, match="pixel"):
        inspect_media(path, limited)


@pytest.mark.parametrize(
    "description",
    [
        "8x8garbage",
        "x8x8",
        "0x8",
        "8x0",
        "12345678x8",
        "no dimensions",
        "SAR 8x8",
        "8x8 (attached pic)",
    ],
)
def test_fallback_rejects_malformed_resolution(settings, monkeypatch, tmp_path, description):
    monkeypatch.setattr(module.shutil, "which", lambda _: None)
    monkeypatch.setattr(
        module,
        "run_tool",
        lambda *args: CompletedProcess(
            [],
            1,
            "",
            f"Input #0, mov, from 'fixture':\n Duration: 00:00:01.00\n Stream #0:0: Video: mpeg4, yuv420p, {description}\n",
        ),
    )
    with pytest.raises(MediaError):
        module._probe_av(tmp_path / "unused", settings)
