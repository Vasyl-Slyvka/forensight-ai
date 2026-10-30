"""Test-only provider response fixtures; these tests never contact a paid API."""

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from app.adapters.local_ml import analyze_local_ml, local_ml_capability
from app.adapters.providers import (
    ProviderResponseError,
    analyze_openai,
    analyze_resemble,
    normalize_openai,
    normalize_resemble,
)
from app.core.config import Settings
from app.schemas import AnalysisOptions, MediaAsset


@pytest.fixture
def media():
    return MediaAsset(modality="image", mime_type="image/png", size_bytes=10, sha256="a" * 64)


def options(provider="openai", watermark=False):
    return AnalysisOptions(
        mode="hybrid", detectors=[provider], external_consent=True, watermark_consent=watermark
    )


def test_openai_normalizes_independent_signals(media):
    evidence = normalize_openai(
        {
            "object": "content_provenance_check",
            "results": [
                {
                    "type": "c2pa",
                    "outcome": "detected",
                    "validation_state": "trusted",
                    "issuer": "OpenAI",
                    "model": "gpt-image",
                },
                {"type": "synthid", "outcome": "not_detected", "model": None},
            ],
        },
        media,
    )
    assert [e.finding for e in evidence] == ["detected", "not_detected"]
    assert evidence[0].details["verification_basis"] == "provider_claim"
    assert evidence[1].evidence_group == "synthid:" + media.sha256


def test_openai_invalid_is_not_trusted(media):
    with pytest.raises(ProviderResponseError):
        normalize_openai(
            {
                "object": "content_provenance_check",
                "results": [{"type": "c2pa", "outcome": "detected", "validation_state": "invalid"}],
            },
            media,
        )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"object": "content_provenance_check", "results": []},
        {
            "object": "content_provenance_check",
            "results": [{"type": "synthid", "outcome": "unknown"}],
        },
    ],
)
def test_openai_malformed_results_fail(media, payload):
    with pytest.raises(ProviderResponseError):
        normalize_openai(payload, media)


def test_local_mode_makes_no_external_calls(media):
    async def run():
        def forbidden(request):
            pytest.fail("Local mode sent a network request")

        async with httpx.AsyncClient(transport=httpx.MockTransport(forbidden)) as client:
            settings = Settings(enable_external=True, openai_api_key="test-secret")
            result = await analyze_openai(
                Path("nonexistent"), media, settings, AnalysisOptions(), client=client
            )
            assert result[0].status == result[0].finding == "unavailable"

    asyncio.run(run())


def test_openai_multipart_and_sanitization(tmp_path, media):
    path = tmp_path / "original"
    path.write_bytes(b"fixture")

    async def run():
        def handle(request):
            assert request.method == "POST"
            assert request.url.path == "/v1/content_provenance_checks"
            assert request.headers["Authorization"] == "Bearer test-secret"
            assert b'filename="asset.png"' in request.content
            return httpx.Response(
                200,
                json={
                    "object": "content_provenance_check",
                    "results": [
                        {
                            "type": "synthid",
                            "outcome": "not_detected",
                            "model": None,
                            "note": "test-secret",
                            "url": "https://private",
                        }
                    ],
                },
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            result = await analyze_openai(
                path,
                media,
                Settings(enable_external=True, openai_api_key="test-secret"),
                options(),
                client=client,
            )
            serialized = json.dumps([e.model_dump() for e in result])
            assert "test-secret" not in serialized and "https://private" not in serialized
            assert result[0].finding == "not_detected"

    asyncio.run(run())


def test_openai_paid_post_not_retried(tmp_path, media):
    path = tmp_path / "original"
    path.write_bytes(b"fixture")
    calls = []

    async def run():
        def handle(request):
            calls.append(request.method)
            return httpx.Response(429, json={"error": {"message": "secret"}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            result = await analyze_openai(
                path,
                media,
                Settings(enable_external=True, openai_api_key="test-secret"),
                options(),
                client=client,
            )
            assert result[0].status == result[0].finding == "error"

    asyncio.run(run())
    assert calls == ["POST"]


def test_resemble_polling_and_watermark_charge_gate(tmp_path, media):
    path = tmp_path / "original"
    path.write_bytes(b"fixture")
    calls = []

    async def run():
        def handle(request):
            calls.append(request.method)
            if request.method == "POST":
                assert b'name="detect_watermark"\r\n\r\nfalse' in request.content
                assert b'name="zero_retention_mode"\r\n\r\ntrue' in request.content
                return httpx.Response(
                    200,
                    json={"success": True, "item": {"uuid": "test-job", "status": "processing"}},
                )
            assert request.url.path == "/api/v2/detect/test-job"
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "item": {
                        "uuid": "test-job",
                        "status": "completed",
                        "image_metrics": {"label": "fake", "score": 0.91},
                    },
                },
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            settings = Settings(
                enable_external=True,
                resemble_api_key="test-secret",
                enable_resemble_watermark=False,
            )
            result = await analyze_resemble(
                path, media, settings, options("resemble", watermark=True), client=client
            )
            assert result[0].finding == "detected"
            assert result[0].details["target"] == "ai_origin_or_manipulation"

    asyncio.run(run())
    assert calls == ["POST", "GET"]


def test_resemble_http_success_is_not_job_success(tmp_path, media):
    path = tmp_path / "original"
    path.write_bytes(b"fixture")

    async def run():
        def handle(request):
            return httpx.Response(200, json={"success": False, "item": {"status": "failed"}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            result = await analyze_resemble(
                path,
                media,
                Settings(enable_external=True, resemble_api_key="secret"),
                options("resemble"),
                client=client,
            )
            assert result[0].status == "error"

    asyncio.run(run())


def test_resemble_watermark_failure_preserves_classifier(media):
    evidence = normalize_resemble(
        {
            "success": True,
            "item": {
                "status": "completed",
                "image_metrics": {"label": "real", "score": 0.1},
                "watermark": {"status": "failed"},
            },
        },
        media,
        True,
    )
    assert evidence[0].finding == "not_detected"
    assert evidence[1].status == evidence[1].finding == "error"


def test_resemble_synthid_is_separate_provenance(media):
    evidence = normalize_resemble(
        {
            "success": True,
            "item": {
                "status": "completed",
                "image_metrics": {"label": "real", "score": 0.1},
                "watermark": {
                    "status": "completed",
                    "metrics": {"synthid": True, "model_results": []},
                },
            },
        },
        media,
        True,
    )
    assert evidence[0].signal_type == "content"
    assert evidence[1].signal_type == "provenance"
    assert evidence[1].evidence_group == "synthid:" + media.sha256
    assert evidence[1].finding == "detected"


def test_unknown_resemble_label_is_inconclusive(media):
    evidence = normalize_resemble(
        {
            "success": True,
            "item": {
                "status": "completed",
                "image_metrics": {"label": "unrecognized", "score": 0.99},
            },
        },
        media,
        False,
    )
    assert evidence[0].finding == "inconclusive"


def test_unprovisioned_ml_is_unavailable(media):
    settings = Settings(local_model_path="")
    assert local_ml_capability(settings).capability_status == "unavailable"
    result = asyncio.run(analyze_local_ml(Path("nonexistent"), media, settings, AnalysisOptions()))
    assert result[0].status == result[0].finding == "unavailable"


@pytest.mark.parametrize("fail_poll", [False, True])
def test_resemble_waits_for_watermark_and_preserves_classification(
    tmp_path, media, monkeypatch, fail_poll
):
    import app.adapters.providers as module

    calls = []

    async def no_wait(seconds):
        pass

    monkeypatch.setattr(module.asyncio, "sleep", no_wait)
    path = tmp_path / "original"
    path.write_bytes(b"fixture")

    async def run():
        def handle(request):
            calls.append(request.method)
            if request.method == "GET" and fail_poll:
                return httpx.Response(500)
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "item": {
                        "uuid": "test-job",
                        "status": "completed",
                        "image_metrics": {"label": "real", "score": 0.1},
                        "watermark": {
                            "status": "processing" if request.method == "POST" else "completed",
                            "metrics": {"synthid": True},
                        },
                    },
                },
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            settings = Settings(
                enable_external=True, resemble_api_key="test-secret", enable_resemble_watermark=True
            )
            results = await analyze_resemble(
                path, media, settings, options("resemble", True), client=client
            )
            assert results[0].finding == "not_detected"
            assert results[0].status == "completed"
            assert results[1].status == ("error" if fail_poll else "completed")
            if not fail_poll:
                assert results[1].finding == "detected"

    asyncio.run(run())
    assert calls.count("POST") == 1
    assert calls.count("GET") == (3 if fail_poll else 1)
