"""Opt-in documented APIs. Paid creation requests are never automatically repeated."""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
from pathlib import Path
from typing import Any, cast

import httpx

from app.core.config import Settings
from app.schemas import AnalysisOptions, Evidence, MediaAsset, Modality, ProviderCapability

OPENAI_ENDPOINT = "https://api.openai.com/v1/content_provenance_checks"
RESEMBLE_ENDPOINT = "https://app.resemble.ai/api/v2/detect"
EXTENSIONS = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mpeg": ".mp3",
    "audio/flac": ".flac",
    "audio/x-flac": ".flac",
    "audio/aac": ".aac",
    "audio/ogg": ".opus",
    "audio/opus": ".opus",
    "video/mp4": ".mp4",
    "video/quicktime": ".mov",
    "video/webm": ".webm",
}
# Resemble's direct-upload contract names the Ogg container, not the Opus codec.
RESEMBLE_EXTENSIONS = EXTENSIONS | {"audio/ogg": ".ogg", "audio/opus": ".ogg"}


class ProviderResponseError(Exception):
    """Safe error without credentials, file paths, or provider response bodies."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


def _ev(provider: str, media: MediaAsset, summary: str, **kw: Any) -> Evidence:
    detector = kw.pop("detector", "provenance")
    return Evidence(
        provider_id=provider,
        detector_id=f"{provider}.{detector}",
        detector_version=kw.pop("detector_version", "provider-undisclosed"),
        modality=media.modality,
        summary=summary,
        source_asset_hash=media.sha256,
        evidence_group=kw.pop("group", f"{provider}:{detector}:{media.sha256}"),
        status=kw.pop("status", "completed"),
        finding=kw.pop("finding", "inconclusive"),
        signal_type=kw.pop("signal_type", "provenance"),
        **kw,
    )


def _sanitize(value: Any, secrets: tuple[str, ...] = (), depth: int = 0) -> Any:
    if depth > 16:
        return "[depth limit]"
    if isinstance(value, dict):
        return {
            str(k): _sanitize(v, secrets, depth + 1)
            for k, v in list(value.items())[:200]
            if not re.search(r"url|token|authorization|api.?key|secret|password", str(k), re.I)
        }
    if isinstance(value, list):
        return [_sanitize(v, secrets, depth + 1) for v in value[:1000]]
    if isinstance(value, str):
        result = re.sub(r"https?://[^\s\"<>]+", "[URL omitted]", value[:4096])
        for secret in secrets:
            if secret:
                result = result.replace(secret, "[REDACTED]")
        return result
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


async def _json(client: httpx.AsyncClient, method: str, url: str, **kw: Any) -> dict[str, Any]:
    async with client.stream(method, url, **kw) as response:
        if response.status_code >= 400:
            retry_after = _score(response.headers.get("retry-after"))
            raise ProviderResponseError(
                f"Provider returned HTTP {response.status_code}.",
                max(0, retry_after) if retry_after is not None else None,
            )
        content = bytearray()
        async for chunk in response.aiter_bytes():
            content.extend(chunk)
            if len(content) > 2 * 1024 * 1024:
                raise ProviderResponseError("Provider response exceeded the safety limit.")
    try:
        result = json.loads(content)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ProviderResponseError("Provider returned invalid JSON.") from exc
    if not isinstance(result, dict):
        raise ProviderResponseError("Provider response must be a JSON object.")
    return result


def _guard(
    provider: str, media: MediaAsset, settings: Settings, options: AnalysisOptions
) -> list[Evidence] | None:
    key = settings.openai_api_key if provider == "openai" else settings.resemble_api_key
    if (
        options.mode == "local"
        or not options.external_consent
        or not settings.enable_external
        or not key
        or settings.max_external_invocations < 1
    ):
        return [
            _ev(
                provider,
                media,
                "External analysis is disabled, unconfigured, lacks consent, or has zero budget.",
                status="unavailable",
                finding="unavailable",
            )
        ]
    return None


def normalize_openai(payload: dict[str, Any], media: MediaAsset) -> list[Evidence]:
    if payload.get("object") != "content_provenance_check" or not isinstance(
        payload.get("results"), list
    ):
        raise ProviderResponseError("OpenAI returned an unexpected provenance response schema.")
    results: list[Evidence] = []
    seen: set[str] = set()
    for item in payload["results"]:
        if not isinstance(item, dict) or item.get("type") not in {"c2pa", "synthid"}:
            raise ProviderResponseError("OpenAI returned an unsupported provenance result.")
        kind, outcome = item["type"], item.get("outcome")
        if kind in seen or outcome not in {"detected", "not_detected"}:
            raise ProviderResponseError(
                "OpenAI returned duplicate or malformed provenance results."
            )
        seen.add(kind)
        validation = item.get("validation_state")
        if kind == "c2pa" and validation not in {"trusted", "valid", "invalid", "not_present"}:
            raise ProviderResponseError("OpenAI returned an unknown C2PA validation state.")
        if kind == "c2pa" and outcome == "detected" and validation not in {"trusted", "valid"}:
            raise ProviderResponseError("OpenAI returned inconsistent C2PA evidence.")
        results.append(
            _ev(
                "openai",
                media,
                f"OpenAI {kind}: {outcome}. Missing signals do not establish human origin.",
                detector=kind,
                finding=outcome,
                group=f"{kind}:{media.sha256}",
                issuer=item.get("issuer"),
                model_identifier=item.get("model"),
                details={
                    "raw_response": _sanitize(item),
                    "verification_basis": "provider_claim",
                    "validation_state": validation,
                    "signal": kind,
                    "target": "ai_origin",
                    "ai_generation_declared": outcome == "detected" if kind == "c2pa" else None,
                },
                raw_response_reference=f"inline:details.raw_response:{kind}",
            )
        )
    if not results:
        raise ProviderResponseError("OpenAI returned no applicable provenance results.")
    return results


async def analyze_openai(
    path: Path,
    media: MediaAsset,
    settings: Settings,
    options: AnalysisOptions,
    *,
    client: httpx.AsyncClient | None = None,
) -> list[Evidence]:
    guarded = _guard("openai", media, settings, options)
    if guarded:
        return guarded
    duration = media.metadata.get("duration_seconds", media.metadata.get("duration", 0))
    if (
        media.modality not in {"image", "audio"}
        or media.mime_type not in EXTENSIONS
        or media.size_bytes > 50 * 1024 * 1024
        or (
            media.modality == "audio"
            and (not isinstance(duration, (int, float)) or not 0 < duration <= 60)
        )
    ):
        return [
            _ev(
                "openai",
                media,
                "OpenAI accepts images/audio up to 50 MiB; audio must be at most 60 seconds.",
                status="unsupported",
                finding="unsupported",
            )
        ]
    if client is None:
        async with httpx.AsyncClient(
            timeout=settings.provider_timeout_seconds, follow_redirects=False, trust_env=False
        ) as session:
            return await analyze_openai(path, media, settings, options, client=session)
    started = time.monotonic()
    try:
        async with asyncio.timeout(settings.provider_timeout_seconds):
            with path.open("rb") as source:
                payload = await _json(
                    client,
                    "POST",
                    OPENAI_ENDPOINT,
                    headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                    files={
                        "file": (
                            f"asset{EXTENSIONS[media.mime_type]}",
                            source,
                            "audio/ogg" if media.mime_type == "audio/opus" else media.mime_type,
                        )
                    },
                )
        results = normalize_openai(_sanitize(payload, (settings.openai_api_key,)), media)
    except (httpx.HTTPError, ProviderResponseError, TimeoutError, OSError, ValueError) as exc:
        message = (
            str(exc)
            if isinstance(exc, ProviderResponseError)
            else "OpenAI request failed or timed out; the request was not repeated."
        )
        results = [_ev("openai", media, message, status="error", finding="error", error=message)]
    for result in results:
        result.execution_time_ms = round((time.monotonic() - started) * 1000)
    return results


def _score(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (ValueError, TypeError):
        return None
    return number if math.isfinite(number) else None


def _label_finding(label: Any) -> str:
    if not isinstance(label, str):
        return "inconclusive"
    label = label.strip().lower().replace("_", " ")
    if label in {"fake", "likely fake", "synthetic", "manipulated"}:
        return "detected"
    if label in {"real", "likely real", "genuine", "authentic"}:
        return "not_detected"
    return "inconclusive"


def normalize_resemble(
    payload: dict[str, Any], media: MediaAsset, watermark_requested: bool
) -> list[Evidence]:
    item = payload.get("item")
    if (
        payload.get("success") is not True
        or not isinstance(item, dict)
        or item.get("status") != "completed"
    ):
        raise ProviderResponseError(
            "Resemble returned unsuccessful, incomplete, or malformed results."
        )
    results: list[Evidence] = []
    metric_names = {
        "image": [("image_metrics", "image")],
        "audio": [("metrics", "audio")],
        "video": [("video_metrics", "video"), ("metrics", "audio")],
    }
    for name, modality in metric_names[media.modality]:
        metric = item.get(name)
        if not isinstance(metric, dict):
            continue
        finding = _label_finding(metric.get("label"))
        result = _ev(
            "resemble",
            media,
            f"Resemble {modality} detector label: {metric.get('label', 'missing')}. This is not a calibrated authenticity probability.",
            signal_type="content",
            detector=f"{modality}_classifier",
            finding=finding,
            raw_score=_score(metric.get("aggregated_score", metric.get("score"))),
            score_semantics="Provider-native score, not independently calibrated; finding uses the explicit provider label only.",
            model_identifier="resemble-detect",
            details={
                "raw_response": _sanitize(metric),
                "provider_job_id": item.get("uuid"),
                "verification_basis": "provider_claim",
                "target": "ai_origin_or_manipulation",
            },
            raw_response_reference=f"inline:details.raw_response:{name}",
        )
        result.modality = cast(Modality, modality)
        results.append(result)
    if not results:
        results.append(
            _ev(
                "resemble",
                media,
                "Detection completed without applicable classifier metrics.",
                signal_type="content",
                detector="classifier",
                finding="inconclusive",
            )
        )
    if watermark_requested:
        watermark = item.get("watermark")
        if not isinstance(watermark, dict) or watermark.get("status") != "completed":
            results.append(
                _ev(
                    "resemble",
                    media,
                    "Requested watermark analysis failed; classifier evidence remains separate.",
                    detector="watermark",
                    status="error",
                    finding="error",
                    error="Watermark analysis unavailable.",
                )
            )
        else:
            metrics = watermark.get("metrics")
            if not isinstance(metrics, dict):
                metrics = {}
            synthid = metrics.get("synthid")
            if isinstance(synthid, bool):
                results.append(
                    _ev(
                        "resemble",
                        media,
                        "Resemble reported a SynthID watermark result (provider claim).",
                        detector="synthid",
                        finding="detected" if synthid else "not_detected",
                        group=f"synthid:{media.sha256}",
                        details={
                            "signal": "synthid",
                            "target": "ai_origin",
                            "verification_basis": "provider_claim",
                            "raw_response": {"synthid": synthid},
                        },
                    )
                )
            models = metrics.get("model_results", [])
            if isinstance(models, list):
                for index, model in enumerate(models[:30]):
                    if not isinstance(model, dict):
                        continue
                    detected = model.get("detected")
                    success = model.get("status") in {"succeeded", "completed"} and isinstance(
                        detected, bool
                    )
                    results.append(
                        _ev(
                            "resemble",
                            media,
                            "Resemble provider-specific watermark check.",
                            detector=f"watermark.{index}",
                            finding=("detected" if detected else "not_detected")
                            if success
                            else "error",
                            status="completed" if success else "error",
                            model_identifier=model.get("model_version"),
                            group=f"synthid:{media.sha256}"
                            if "synthid" in str(model.get("model_version", "")).lower()
                            else f"resemble-watermark:{model.get('model_version', index)}:{media.sha256}",
                            details={
                                "signal": "provider_watermark",
                                "target": "ai_origin",
                                "verification_basis": "provider_claim",
                                "raw_response": _sanitize(model),
                            },
                        )
                    )
            if not isinstance(synthid, bool) and not models:
                results.append(
                    _ev(
                        "resemble",
                        media,
                        "Watermark processing completed without explicit detector outcomes.",
                        detector="watermark",
                    )
                )
    return results


async def analyze_resemble(
    path: Path,
    media: MediaAsset,
    settings: Settings,
    options: AnalysisOptions,
    *,
    client: httpx.AsyncClient | None = None,
) -> list[Evidence]:
    guarded = _guard("resemble", media, settings, options)
    if guarded:
        return guarded
    if media.size_bytes > 150_000_000 or media.mime_type not in RESEMBLE_EXTENSIONS:
        return [
            _ev(
                "resemble",
                media,
                "Resemble direct upload exceeds 150 MB or uses an unsupported format.",
                status="unsupported",
                finding="unsupported",
            )
        ]
    if client is None:
        async with httpx.AsyncClient(
            timeout=settings.provider_timeout_seconds, follow_redirects=False, trust_env=False
        ) as session:
            return await analyze_resemble(path, media, settings, options, client=session)
    started = time.monotonic()
    watermark_requested = settings.enable_resemble_watermark and options.watermark_consent
    headers = {"Authorization": f"Bearer {settings.resemble_api_key}"}
    payload: dict[str, Any] = {}
    completed_payload: dict[str, Any] | None = None
    try:
        async with asyncio.timeout(settings.provider_timeout_seconds):
            with path.open("rb") as source:
                payload = await _json(
                    client,
                    "POST",
                    RESEMBLE_ENDPOINT,
                    headers=headers,
                    files={
                        "file": (
                            f"asset{RESEMBLE_EXTENSIONS[media.mime_type]}",
                            source,
                            media.mime_type,
                        )
                    },
                    data={
                        "detect_watermark": str(watermark_requested).lower(),
                        "zero_retention_mode": "true",
                        "intelligence": "false",
                        "use_reverse_search": "false",
                        "audio_source_tracing": "false",
                    },
                )
            poll_count = 0
            while True:
                item = payload.get("item")
                if payload.get("success") is not True or not isinstance(item, dict):
                    raise ProviderResponseError(
                        "Resemble returned unsuccessful job creation/status."
                    )
                state = item.get("status")
                if state == "completed":
                    completed_payload = payload
                    watermark = item.get("watermark")
                    pending_watermark = (
                        watermark_requested
                        and isinstance(watermark, dict)
                        and watermark.get("status") in {"pending", "processing"}
                    )
                    if not pending_watermark:
                        break
                elif state == "failed":
                    raise ProviderResponseError("Resemble detection reported terminal failure.")
                elif state != "processing":
                    raise ProviderResponseError("Resemble returned an unknown job state.")
                job_id = item.get("uuid")
                if not isinstance(job_id, str) or not re.fullmatch(r"[a-zA-Z0-9-]{1,128}", job_id):
                    raise ProviderResponseError("Resemble returned an invalid job identifier.")
                if poll_count >= 120:
                    raise ProviderResponseError("Resemble polling invocation limit reached.")
                await asyncio.sleep(min(0.5 * 2 ** min(poll_count, 3), 4))
                for attempt in range(3):
                    try:
                        payload = await _json(
                            client, "GET", f"{RESEMBLE_ENDPOINT}/{job_id}", headers=headers
                        )
                        break
                    except (httpx.TransportError, ProviderResponseError) as exc:
                        transient = isinstance(exc, httpx.TransportError) or bool(
                            re.search(r"HTTP (429|5\d\d)", str(exc))
                        )
                        if attempt == 2 or not transient:
                            raise
                        retry_after = (
                            exc.retry_after if isinstance(exc, ProviderResponseError) else None
                        )
                        await asyncio.sleep(
                            retry_after if retry_after is not None else 0.5 * 2**attempt
                        )
                poll_count += 1
        results = normalize_resemble(
            _sanitize(payload, (settings.resemble_api_key,)), media, watermark_requested
        )
    except (httpx.HTTPError, ProviderResponseError, TimeoutError, OSError, ValueError) as exc:
        message = (
            str(exc)
            if isinstance(exc, ProviderResponseError)
            else "Resemble failed or timed out; job creation was not repeated. Remote processing may continue."
        )
        results = [
            _ev(
                "resemble",
                media,
                message,
                status="error",
                finding="error",
                error=message,
                signal_type="content",
            )
        ]
        if completed_payload is not None:
            try:
                partial = normalize_resemble(
                    _sanitize(completed_payload, (settings.resemble_api_key,)),
                    media,
                    watermark_requested,
                )
                for item in partial:
                    if item.status == "error":
                        item.error = message
                results = partial
            except (ProviderResponseError, ValueError, TypeError):
                pass
    for result in results:
        result.execution_time_ms = round((time.monotonic() - started) * 1000)
    return results


def provider_capabilities(settings: Settings) -> list[ProviderCapability]:
    return [
        ProviderCapability(
            provider_id="openai",
            display_name="OpenAI provenance",
            version="1",
            supported_modalities=["image", "audio"],
            supported_signal_types=["provenance"],
            requirements=[
                "FORENSIGHT_OPENAI_API_KEY",
                "FORENSIGHT_ENABLE_EXTERNAL=true",
                "Per-analysis upload consent",
            ],
            capability_status="available"
            if settings.enable_external
            and settings.openai_api_key
            and settings.max_external_invocations > 0
            else "unavailable",
            external=True,
            description="Supported OpenAI C2PA and SynthID signals from original media.",
            limitations=[
                "50 MiB; audio up to 60 seconds; no video",
                "Account access and rate limits apply; live credentials not validated.",
                "Negative results do not establish human origin.",
            ],
        ),
        ProviderCapability(
            provider_id="resemble",
            display_name="Resemble Detect",
            version="2",
            supported_modalities=["image", "audio", "video"],
            supported_signal_types=["content", "provenance"],
            requirements=[
                "FORENSIGHT_RESEMBLE_API_KEY",
                "FORENSIGHT_ENABLE_EXTERNAL=true",
                "Per-analysis upload/billing consent",
            ],
            capability_status="available"
            if settings.enable_external
            and settings.resemble_api_key
            and settings.max_external_invocations > 0
            else "unavailable",
            external=True,
            description="Optional paid classifier through authenticated upload and bounded polling.",
            limitations=[
                "150 MB direct upload",
                "Watermark analysis requires separate server setting and per-analysis consent; adds a charge.",
                "Remote work may continue after local cancellation; no live credentials validated.",
            ],
        ),
        ProviderCapability(
            provider_id="google_synthid",
            display_name="Google SynthID (manual)",
            version="unavailable",
            supported_modalities=["image", "audio", "video"],
            supported_signal_types=["provenance"],
            requirements=["Supported official verifier"],
            capability_status="manual",
            external=True,
            description="No direct public detector API established in official documentation.",
            limitations=[
                "No automated adapter; use supported providers or official Gemini verification."
            ],
        ),
        ProviderCapability(
            provider_id="elevenlabs",
            display_name="ElevenLabs Audio Detector (manual)",
            version="unavailable",
            supported_modalities=["audio"],
            supported_signal_types=["provenance", "content"],
            requirements=["Signed-in ElevenLabs account"],
            capability_status="manual",
            external=True,
            description="Official browser verification only; no documented detector API established.",
            limitations=[
                "Browser tool may fall back to legacy classifier; record which signal was reported.",
                "No automated upload or UI scraping.",
            ],
        ),
    ]
