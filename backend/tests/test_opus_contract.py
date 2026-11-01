import asyncio

import httpx

from app.adapters.providers import analyze_openai, analyze_resemble
from app.schemas import AnalysisOptions
from app.services.media import ffmpeg_binary, inspect_media, run_tool


def test_generated_ogg_opus_preserves_bytes_and_provider_specific_names(tmp_path, settings):
    path = tmp_path / "private.opus"
    result = run_tool(
        [
            ffmpeg_binary(settings),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=0.2",
            "-c:a",
            "libopus",
            str(path),
        ],
        settings,
    )
    assert result.returncode == 0
    media = inspect_media(path, settings)
    assert media.mime_type == "audio/ogg"
    original = path.read_bytes()
    calls = []

    async def run():
        def handle(request):
            calls.append(request.url.host)
            assert original in request.content
            assert b"Content-Type: audio/ogg" in request.content
            assert b"private.opus" not in request.content
            if request.url.host == "app.resemble.ai":
                assert b'filename="asset.ogg"' in request.content
                return httpx.Response(
                    200,
                    json={
                        "success": True,
                        "item": {
                            "status": "completed",
                            "metrics": {"label": "real", "score": 0.1},
                        },
                    },
                )
            assert b'filename="asset.opus"' in request.content
            return httpx.Response(
                200,
                json={
                    "object": "content_provenance_check",
                    "results": [
                        {"type": "synthid", "outcome": "not_detected"},
                    ],
                },
            )

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            enabled = settings.model_copy(
                update={
                    "enable_external": True,
                    "resemble_api_key": "fixture",
                    "openai_api_key": "fixture",
                }
            )
            for provider, adapter in [("resemble", analyze_resemble), ("openai", analyze_openai)]:
                evidence = await adapter(
                    path,
                    media,
                    enabled,
                    AnalysisOptions(
                        mode="hybrid",
                        detectors=[provider],
                        external_consent=True,
                    ),
                    client=client,
                )
                assert evidence[0].status == "completed"

    asyncio.run(run())
    assert calls == ["app.resemble.ai", "api.openai.com"]
    assert path.read_bytes() == original
