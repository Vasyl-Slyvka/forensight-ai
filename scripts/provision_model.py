"""Explicitly download the licensed model at an immutable Hub revision; never called by inference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.adapters.local_ml import MANIFEST, MODEL_FILES, MODEL_ID
from app.services.media import hash_file


def provision(output: Path, revision: str) -> dict:
    from huggingface_hub import HfApi, snapshot_download

    info = HfApi(token=False).model_info(MODEL_ID, revision=revision, files_metadata=True)
    license_id = info.card_data.get("license") if info.card_data else None
    if license_id != "apache-2.0" or not info.sha:
        raise ValueError(
            "The official model metadata does not establish the expected license/revision"
        )
    snapshot_download(
        MODEL_ID,
        revision=info.sha,
        token=False,
        local_dir=output,
        allow_patterns=[*MODEL_FILES, "README.md"],
        max_workers=2,
    )
    checksums = {name: hash_file(output / name) for name in MODEL_FILES}
    weights = next(item for item in info.siblings if item.rfilename == "model.safetensors")
    upstream = getattr(weights.lfs, "sha256", None)
    if upstream and upstream != checksums["model.safetensors"]:
        raise ValueError("Downloaded weights do not match the official Hub LFS SHA-256")
    metadata = {
        "model_id": MODEL_ID,
        "revision": info.sha,
        "license": license_id,
        "sha256": checksums,
        "upstream_weights_sha256": upstream,
    }
    (output / MANIFEST).write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("models/dima806"))
    parser.add_argument(
        "--revision",
        default="main",
        help="Resolve once to an immutable commit; pass a full SHA to reproduce",
    )
    arguments = parser.parse_args()
    result = provision(arguments.output, arguments.revision)
    print(json.dumps(result, indent=2))
    print(f"Set FORENSIGHT_LOCAL_MODEL_PATH={arguments.output.resolve()}")
    print(f"Set FORENSIGHT_LOCAL_MODEL_REVISION={result['revision']}")
