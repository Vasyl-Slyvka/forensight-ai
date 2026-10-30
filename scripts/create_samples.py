"""Create original pipeline fixtures, never a detector accuracy benchmark."""

from __future__ import annotations

import argparse
import math
import struct
import subprocess
import wave
from pathlib import Path
from shutil import which

from PIL import Image, ImageDraw, PngImagePlugin


def create_samples(output: Path, video: bool = False) -> None:
    output.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (640, 400), "#0b1420")
    draw = ImageDraw.Draw(image)
    for index in range(10):
        x = 40 + index * 58
        draw.line((x, 80, x, 300), fill=(30, 100 + index * 10, 150), width=3)
    draw.text((40, 35), "ForenSight / ORIGINAL PIPELINE FIXTURE", fill="#bceefa")
    draw.text((40, 340), "Procedural fixture. Not an authenticity benchmark.", fill="#bceefa")
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Description", "Original procedural fixture; no authenticity label implied.")
    image.save(output / "sample.png", pnginfo=metadata)
    image.save(output / "sample.jpg", quality=90)
    image.save(output / "sample.webp")
    sample_rate = 16000
    with wave.open(str(output / "sample.wav"), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        samples = [
            int(2000 * math.sin(2 * math.pi * 440 * n / sample_rate))
            for n in range(sample_rate * 2)
        ]
        audio.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    if video:
        executable = which("ffmpeg")
        if not executable:
            import imageio_ffmpeg

            executable = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run(
            [
                executable,
                "-nostdin",
                "-y",
                "-loop",
                "1",
                "-i",
                str(output / "sample.png"),
                "-i",
                str(output / "sample.wav"),
                "-t",
                "2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                str(output / "sample.mp4"),
            ],
            check=True,
            timeout=45,
            capture_output=True,
        )
    print(f"Created original fixtures in {output.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("examples/generated"))
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args()
    create_samples(args.output, args.video)
