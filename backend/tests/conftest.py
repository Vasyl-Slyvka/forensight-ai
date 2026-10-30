import io
from pathlib import Path

import pytest
from PIL import Image

from app.core.config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(data_dir=tmp_path / "store", _env_file=None)


@pytest.fixture
def image_bytes() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (96, 64), (18, 101, 128)).save(output, format="PNG")
    return output.getvalue()
