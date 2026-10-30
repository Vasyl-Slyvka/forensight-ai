"""Model identity/checksum guards plus an explicitly opted-in real runtime check."""

import asyncio
import json
import os

import pytest

from app.adapters.local_ml import (
    MANIFEST,
    MODEL_FILES,
    MODEL_ID,
    _infer,
    _manifest,
    analyze_local_ml,
)
from app.core.config import Settings
from app.schemas import AnalysisOptions
from app.services.media import hash_file, inspect_media


def provision_fixture(tmp_path):
    # These are invalid model bytes for testing verification, never fake inference.
    for name in MODEL_FILES:
        (tmp_path / name).write_bytes(b"checksum validation fixture")
    metadata = {
        "model_id": MODEL_ID,
        "revision": "a" * 40,
        "license": "apache-2.0",
        "sha256": {name: hash_file(tmp_path / name) for name in MODEL_FILES},
    }
    (tmp_path / MANIFEST).write_text(json.dumps(metadata))
    return metadata


def test_model_revision_is_explicit(tmp_path):
    provision_fixture(tmp_path)
    assert (
        _manifest(
            Settings(local_model_path=str(tmp_path), local_model_revision="b" * 40, _env_file=None)
        )
        is None
    )


def test_changed_weights_fail_before_loading(tmp_path, monkeypatch):
    import app.adapters.local_ml as module

    provision_fixture(tmp_path)
    (tmp_path / "model.safetensors").write_bytes(b"modified weights")

    def forbidden(*args):
        pytest.fail("Unverified weights reached model loading")

    monkeypatch.setattr(module, "_load", forbidden)
    with pytest.raises(ValueError, match="checksum mismatch"):
        _infer(
            tmp_path / "unused.png",
            Settings(local_model_path=str(tmp_path), local_model_revision="", _env_file=None),
        )


def test_unrecognized_model_manifest_is_unavailable(tmp_path):
    metadata = provision_fixture(tmp_path)
    metadata["model_id"] = "not-the-reviewed-model"
    (tmp_path / MANIFEST).write_text(json.dumps(metadata))
    assert (
        _manifest(Settings(local_model_path=str(tmp_path), local_model_revision="", _env_file=None))
        is None
    )


@pytest.mark.skipif(
    not os.environ.get("FORENSIGHT_TEST_MODEL_PATH"), reason="Opt-in real weights runtime test"
)
def test_real_local_model_adapter(image_bytes, tmp_path):
    settings = Settings(local_model_path=os.environ["FORENSIGHT_TEST_MODEL_PATH"], _env_file=None)
    path = tmp_path / "procedural.png"
    path.write_bytes(image_bytes)
    result = asyncio.run(
        analyze_local_ml(path, inspect_media(path, settings), settings, AnalysisOptions())
    )[0]
    assert result.status == "completed", result
    assert 0 <= result.raw_score <= 1
    assert result.details["target"] == "ai_origin"
    assert result.details["weights_sha256"] == _manifest(settings)["sha256"]["model.safetensors"]
    assert result.finding == ("detected" if result.details["label"] == "fake" else "not_detected")
