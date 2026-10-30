"""Optional CPU image classifier. Never downloads weights during analysis."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.schemas import AnalysisOptions, Evidence, MediaAsset, ProviderCapability
from app.services.media import IMAGE_MIMES, hash_file, run_tool

MODEL_ID = "dima806/deepfake_vs_real_image_detection"
MODEL_FILES = ("config.json", "preprocessor_config.json", "model.safetensors")
MANIFEST = ".forensight-model.json"


def _manifest(settings: Settings) -> dict[str, Any] | None:
    if not settings.local_model_path:
        return None
    root = Path(settings.local_model_path)
    try:
        path = root / MANIFEST
        if path.stat().st_size > 16384:
            return None
        metadata = json.loads(path.read_text(encoding="utf-8"))
        if (
            metadata.get("model_id") != MODEL_ID
            or metadata.get("license") != "apache-2.0"
            or not re.fullmatch(r"[0-9a-f]{40}", metadata.get("revision", ""))
        ):
            return None
        if settings.local_model_revision and settings.local_model_revision != metadata["revision"]:
            return None
        for name in MODEL_FILES:
            if not (root / name).is_file() or not re.fullmatch(
                r"[0-9a-f]{64}", metadata.get("sha256", {}).get(name, "")
            ):
                return None
        return metadata
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def _ready(settings: Settings) -> bool:
    return bool(
        _manifest(settings)
        and importlib.util.find_spec("torch")
        and importlib.util.find_spec("transformers")
    )


def local_ml_capability(settings: Settings) -> ProviderCapability:
    metadata = _manifest(settings) or {}
    return ProviderCapability(
        provider_id="local_ml",
        display_name="Local ViT research classifier",
        version=metadata.get("revision", "unprovisioned"),
        supported_modalities=["image"],
        supported_signal_types=["content"],
        capability_status="available" if _ready(settings) else "unavailable",
        description="Optional pretrained AI-generated image classifier; CPU inference with local safetensors.",
        requirements=[
            "ML dependencies",
            "scripts/provision_model.py with verified local weights",
            "FORENSIGHT_LOCAL_MODEL_PATH",
        ],
        limitations=[
            "Research use; model card warns of concept drift.",
            "No independent accuracy/calibration validation.",
            "Image classifier only; no audio or temporal video detection.",
        ],
    )


def _load(root: str) -> tuple[Any, Any, Any]:
    import torch
    from transformers import AutoImageProcessor, AutoModelForImageClassification

    torch.set_num_threads(4)
    processor = AutoImageProcessor.from_pretrained(
        root, local_files_only=True, trust_remote_code=False, use_fast=False
    )
    model = (
        AutoModelForImageClassification.from_pretrained(
            root, local_files_only=True, trust_remote_code=False, use_safetensors=True
        )
        .to("cpu")
        .eval()
    )
    return torch, processor, model


def _infer(path: Path, settings: Settings) -> tuple[float, str, str]:
    from PIL import Image

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    metadata = _manifest(settings)
    if metadata is None:
        raise ValueError("Model provisioning manifest is missing or invalid")
    root = Path(settings.local_model_path).resolve()
    for name in MODEL_FILES:
        if hash_file(root / name) != metadata["sha256"][name]:
            raise ValueError("Local model checksum mismatch")
    torch, processor, model = _load(str(Path(settings.local_model_path).resolve()))
    with Image.open(path, formats=list(IMAGE_MIMES)) as image:
        inputs = processor(images=image.convert("RGB"), return_tensors="pt")
    with torch.inference_mode():
        scores = model(**inputs).logits.softmax(dim=-1)[0]
    labels = {int(key): str(value).lower() for key, value in model.config.id2label.items()}
    fake = [key for key, label in labels.items() if label == "fake"]
    if len(fake) != 1 or set(labels.values()) != {"fake", "real"}:
        raise ValueError("Expected the documented Fake/Real label mapping")
    return (
        float(scores[fake[0]].item()),
        labels[int(scores.argmax().item())],
        metadata["sha256"]["model.safetensors"],
    )


async def analyze_local_ml(
    path: Path, media: MediaAsset, settings: Settings, options: AnalysisOptions
) -> list[Evidence]:
    metadata = _manifest(settings) or {}
    common: dict[str, Any] = dict(
        provider_id="local_ml",
        detector_id="vit_ai_image",
        modality=media.modality,
        signal_type="content",
        source_asset_hash=media.sha256,
        evidence_group=f"vit:{media.sha256}",
        detector_version=metadata.get("revision", "unprovisioned"),
        model_identifier=MODEL_ID,
    )
    if media.modality != "image":
        return [
            Evidence(
                **common,
                status="unsupported",
                finding="unsupported",
                summary="This local classifier supports images only.",
            )
        ]
    if not _ready(settings):
        return [
            Evidence(
                **common,
                status="unavailable",
                finding="unavailable",
                summary="Local weights or optional ML dependencies are not provisioned.",
            )
        ]
    started = time.monotonic()
    try:
        result = await asyncio.to_thread(
            run_tool,
            [
                sys.executable,
                "-m",
                "app.adapters.local_ml",
                str(path),
                str(Path(settings.local_model_path).resolve()),
            ],
            settings,
        )
        raw = json.loads(result.stdout)
        if result.returncode != 0 or "error" in raw or raw.get("label") not in {"fake", "real"}:
            raise ValueError("Local model loading or inference failed")
        score, label, weights_hash = raw["score"], raw["label"], raw["weights_sha256"]
        return [
            Evidence(
                **common,
                status="completed",
                finding="detected" if label == "fake" else "not_detected",
                summary=f"Research image classifier label: {label}. This is not proof of authenticity or manipulation.",
                raw_score=score,
                score_semantics="Uncalibrated softmax score for Fake class; binary argmax decision.",
                execution_time_ms=(time.monotonic() - started) * 1000,
                details={
                    "target": "ai_origin",
                    "weights_sha256": weights_hash,
                    "label": label,
                    "limitations": [
                        "Known concept drift; no independent local accuracy validation."
                    ],
                },
            )
        ]
    except Exception:
        return [
            Evidence(
                **common,
                status="error",
                finding="error",
                error="Local model inference failed, timed out, or failed checksum verification.",
                summary="Local model loading or inference failed; no classification result was produced.",
            )
        ]


if __name__ == "__main__":
    try:
        score, label, checksum = _infer(
            Path(sys.argv[1]), Settings(local_model_path=sys.argv[2], _env_file=None)
        )
        print(
            json.dumps(
                {"score": score, "label": label, "weights_sha256": checksum}, allow_nan=False
            )
        )
    except Exception:
        print(json.dumps({"error": "Local model validation or inference failed"}))
