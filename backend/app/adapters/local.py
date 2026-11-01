import asyncio
import importlib.metadata
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.schemas import AnalysisOptions, Evidence, MediaAsset, ProviderCapability
from app.services.media import run_tool


def local_capabilities(settings: Settings | None = None) -> list[ProviderCapability]:
    has_c2pa = importlib.util.find_spec("c2pa") is not None
    return [
        ProviderCapability(
            provider_id="diagnostics",
            display_name="Media diagnostics",
            supported_modalities=["image", "audio", "video"],
            supported_signal_types=["diagnostic"],
            capability_status="available",
            description="Container, dimensions, metadata and stream consistency inspection.",
            limitations=[
                "Technical diagnostics are not a validated AI or manipulation classifier."
            ],
        ),
        ProviderCapability(
            provider_id="c2pa",
            display_name="Local Content Credentials",
            version=importlib.metadata.version("c2pa-python") if has_c2pa else "unavailable",
            supported_modalities=["image", "audio", "video"],
            supported_signal_types=["provenance"],
            capability_status="available" if has_c2pa else "unavailable",
            requirements=["c2pa-python optional extra"],
            description="Offline native C2PA SDK manifest and signature inspection of the original file.",
            limitations=[
                "No remote manifests or revocation network requests.",
                "Operator-supplied trust anchors configured."
                if settings and settings.c2pa_trust_anchors_path
                else "No trust anchors are bundled; signer trust can remain unestablished.",
                "Missing credentials do not establish human origin.",
            ],
        ),
    ]


async def analyze_diagnostics(
    path: Path, media: MediaAsset, settings: Settings, options: AnalysisOptions | None = None
) -> list[Evidence]:
    metadata = media.metadata
    warnings: list[str] = []
    exif = metadata.get("exif", {})
    if exif.get("306") and exif.get("36867") and exif["306"] < exif["36867"]:
        warnings.append("EXIF modification time precedes the declared original capture time.")
    streams = metadata.get("streams", [])
    durations = [float(s["duration"]) for s in streams if s.get("duration") not in (None, "N/A")]
    if len(durations) > 1 and max(durations) - min(durations) > 1:
        warnings.append(
            "Audio/video stream durations differ by more than one second; this may be ordinary editing."
        )
    starts = [float(s["start_time"]) for s in streams if s.get("start_time") not in (None, "N/A")]
    if len(starts) > 1 and max(starts) - min(starts) > 0.25:
        warnings.append(
            "Stream start times differ by more than 250 ms; this is not a lip synchronization assessment."
        )
    return [
        Evidence(
            provider_id="diagnostics",
            detector_id="technical-inspection",
            modality=media.modality,
            signal_type="diagnostic",
            status="completed",
            finding="inconclusive" if warnings else "not_detected",
            summary="Technical inconsistencies observed."
            if warnings
            else "No supported technical inconsistency observed.",
            source_asset_hash=media.sha256,
            evidence_group=f"diagnostics:{media.sha256}",
            details={
                "metadata": metadata,
                "warnings": warnings,
                "limitations": [
                    "Metadata is editable and can be absent.",
                    "These checks do not classify AI generation or establish authenticity.",
                ],
            },
        )
    ]


def normalize_c2pa(raw: dict[str, Any], media: MediaAsset) -> Evidence:
    state = str(raw.get("state", "error"))
    try:
        sdk_version = importlib.metadata.version("c2pa-python")
    except importlib.metadata.PackageNotFoundError:
        sdk_version = "unavailable"
    common: dict[str, Any] = {
        "provider_id": "c2pa",
        "detector_id": "c2pa-sdk",
        "detector_version": sdk_version,
        "modality": media.modality,
        "signal_type": "provenance",
        "source_asset_hash": media.sha256,
        "evidence_group": f"c2pa:{media.sha256}",
    }
    if state != "read":
        status: Any = {
            "missing": "completed",
            "unsupported": "unsupported",
            "unavailable": "unavailable",
        }.get(state, "error")
        finding: Any = "not_detected" if state == "missing" else status
        return Evidence(
            **common,
            status=status,
            finding=finding,
            summary={
                "missing": "No embedded Content Credentials found; origin remains unknown.",
                "unsupported": "C2PA SDK does not support this media format.",
                "unavailable": "Local C2PA SDK is not installed.",
            }.get(state, "C2PA inspection failed."),
            error=raw.get("error"),
            details={"validation_state": "not_present" if state == "missing" else state},
        )
    store = raw.get("store", {})
    manifest = store.get("manifests", {}).get(store.get("active_manifest"), {})
    if not manifest:
        return normalize_c2pa({"state": "missing"}, media)
    validation = str(store.get("validation_state", "unknown")).lower()
    # SDK state controls interpretation; manifest presence alone never establishes validity.
    if validation not in {"trusted", "valid", "invalid"}:
        validation = "unknown"
    actions = [
        action
        for assertion in manifest.get("assertions", [])
        if str(assertion.get("label", "")).startswith("c2pa.actions")
        for action in assertion.get("data", {}).get("actions", [])
    ]
    ai_actions = [
        a
        for a in actions
        if str(a.get("digitalSourceType", "")).rsplit("/", 1)[-1]
        in {"trainedAlgorithmicMedia", "compositeWithTrainedAlgorithmicMedia"}
    ]
    issuer = manifest.get("signature_info", {}).get("issuer")
    return Evidence(
        **common,
        status="completed",
        finding="detected",
        issuer=issuer,
        summary=f"Content Credentials present; SDK validation state: {validation}.",
        details={
            "validation_state": validation,
            "manifest_id": store.get("active_manifest"),
            "declared_ai_actions": ai_actions,
            "ai_generation_declared": bool(ai_actions),
            "cryptographically_valid": validation in {"valid", "trusted"},
            "signer_trusted": validation == "trusted",
            "trust_policy": "operator-supplied anchors"
            if raw.get("trust_anchors_configured")
            else "no configured trust anchors",
            "store": store,
            "limitations": [
                "Claims describe signed assertions, not factual truth.",
                "Trust depends on operator-supplied anchors. Remote manifests and OCSP are disabled.",
            ],
        },
    )


async def analyze_c2pa(
    path: Path, media: MediaAsset, settings: Settings, options: AnalysisOptions | None = None
) -> list[Evidence]:
    if importlib.util.find_spec("c2pa") is None:
        return [normalize_c2pa({"state": "unavailable"}, media)]
    result = await asyncio.to_thread(
        run_tool,
        [
            sys.executable,
            "-m",
            "app.adapters.c2pa_worker",
            str(path),
            media.mime_type,
            settings.c2pa_trust_anchors_path,
        ],
        settings,
    )
    if result.returncode != 0:
        return [normalize_c2pa({"state": "error", "error": "C2PA subprocess failed"}, media)]
    try:
        raw = json.loads(result.stdout)
    except ValueError:
        raw = {"state": "error", "error": "Invalid C2PA subprocess output"}
    return [normalize_c2pa(raw, media)]
