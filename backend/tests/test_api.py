import json
import time

import pytest
from fastapi.testclient import TestClient

from app.core.database import Job
from app.main import create_app
from app.schemas import DISCLAIMER


def wait_complete(client, job_id):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        job = client.get(f"/api/v1/analyses/{job_id}").json()
        if job["status"] not in {"queued", "running"}:
            return job
        time.sleep(0.05)
    pytest.fail("Job did not reach a terminal state")


def test_full_local_workflow_and_persistence(settings, image_bytes):
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/capabilities").status_code == 200
        response = client.post(
            "/api/v1/analyses", files={"file": ("../../evil.png", image_bytes, "text/plain")}
        )
        assert response.status_code == 202, response.text
        job_id = response.json()["id"]
        job = wait_complete(client, job_id)
        assert job["status"] == "completed", job
        assert job["filename"] == "evil.png"
        assert job["report"]["disclaimer"] == DISCLAIMER
        evidence = client.get(f"/api/v1/analyses/{job_id}/evidence").json()
        assert {e["provider_id"] for e in evidence} == {"diagnostics", "c2pa"}
        # This executes the real installed SDK against a real unsigned PNG.
        c2pa = next(e for e in evidence if e["provider_id"] == "c2pa")
        assert c2pa["status"] == "completed", c2pa
        assert c2pa["finding"] == "not_detected", c2pa
        report = client.get(f"/api/v1/analyses/{job_id}/report")
        assert report.json()["analysis_id"] == job_id
        assert "attachment" in report.headers["content-disposition"]
        html = client.get(f"/api/v1/analyses/{job_id}/report?format=html")
        assert DISCLAIMER in html.text
        assert client.get("/api/v1/analyses?limit=1").json()["total"] == 1
        assert (settings.assets_dir / job_id / "original").exists()
    with TestClient(create_app(settings)) as client:
        assert client.get(f"/api/v1/analyses/{job_id}").json()["status"] == "completed"
        assert client.delete(f"/api/v1/analyses/{job_id}").status_code == 204
        assert client.get(f"/api/v1/analyses/{job_id}").status_code == 404
        assert not (settings.assets_dir / job_id).exists()


def test_invalid_file_cleaned(settings):
    with TestClient(create_app(settings)) as client:
        result = client.post("/api/v1/analyses", files={"file": ("fake.png", b"evil data")})
        assert result.status_code == 415
        assert list(settings.assets_dir.iterdir()) == []


def test_options_and_cloud_consent(settings, image_bytes):
    with TestClient(create_app(settings)) as client:
        for options, code in [
            ({"detectors": ["openai"]}, 422),
            ({"mode": "hybrid", "detectors": ["openai"]}, 422),
            ({"mode": "hybrid", "detectors": ["openai"], "external_consent": True}, 403),
            ({"detectors": ["diagnostics", "diagnostics"]}, 422),
            ({"not_a_setting": True}, 422),
        ]:
            result = client.post(
                "/api/v1/analyses",
                files={"file": ("file.png", image_bytes)},
                data={"options": json.dumps(options)},
            )
            assert result.status_code == code, result.text


def test_origin_guard_and_request_size(settings):
    with TestClient(create_app(settings)) as client:
        assert (
            client.post("/api/v1/analyses", headers={"origin": "https://evil.example"}).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/analyses", headers={"content-length": str(100 * 1024 * 1024)}
            ).status_code
            == 413
        )
        assert client.get("/api/v1/analyses?limit=1000").status_code == 422
        assert client.get("/api/v1/analyses/../../.env").status_code == 404
        assert client.get("/api/v1/analyses", headers={"host": "evil.example"}).status_code == 400
        schema = client.get("/openapi.json").json()
        assert "Evidence" in schema["components"]["schemas"]
        assert client.get("/docs").status_code == 200
        assert "cdn.jsdelivr.net" in client.get("/docs").headers["content-security-policy"]


def test_queue_cancel_and_recovery(settings, image_bytes):
    with TestClient(create_app(settings, start_worker=False)) as client:
        response = client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)})
        job_id = response.json()["id"]
        assert client.delete(f"/api/v1/analyses/{job_id}").status_code == 409
        assert client.get(f"/api/v1/analyses/{job_id}/report").status_code == 409
        assert client.post(f"/api/v1/analyses/{job_id}/cancel").json()["status"] == "cancelled"
        assert client.delete(f"/api/v1/analyses/{job_id}").status_code == 204
        second = client.post("/api/v1/analyses", files={"file": ("other.png", image_bytes)}).json()[
            "id"
        ]
        db = client.app.state.database
        assert db.claim() == second
    with TestClient(create_app(settings)) as client:
        interrupted = client.get(f"/api/v1/analyses/{second}").json()
        assert interrupted["status"] == "failed"
        assert "not replayed" in interrupted["error"]


def test_streamed_multipart_body_limit(settings):
    settings = settings.model_copy(update={"max_upload_mb": 1})
    boundary = "forensight-test-boundary"
    head = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="test.png"\r\n'
        "Content-Type: image/png\r\n\r\n"
    ).encode()

    def chunks():
        yield head
        for _ in range(4):
            yield b"a" * 1024 * 1024
        yield f"\r\n--{boundary}--\r\n".encode()

    with TestClient(create_app(settings, start_worker=False)) as client:
        result = client.post(
            "/api/v1/analyses",
            content=chunks(),
            headers={"content-type": f"multipart/form-data; boundary={boundary}"},
        )
        assert result.status_code == 413, result.text
        assert list(settings.assets_dir.iterdir()) == []


def test_retention_cleans_associated_files(settings, image_bytes):
    with TestClient(create_app(settings, start_worker=False)) as client:
        job_id = client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)}).json()[
            "id"
        ]
        client.post(f"/api/v1/analyses/{job_id}/cancel")
        with client.app.state.database.session() as session:
            row = session.get(Job, job_id)
            row.expires_at = time.time() - 1
        client.app.state.worker.cleanup()
        assert not (settings.assets_dir / job_id).exists()
        assert client.get(f"/api/v1/analyses/{job_id}").status_code == 404


def test_queue_budget_rejects_additional_upload(settings, image_bytes):
    limited = settings.model_copy(update={"max_pending_jobs": 1})
    with TestClient(create_app(limited, start_worker=False)) as client:
        assert (
            client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)}).status_code
            == 202
        )
        assert (
            client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)}).status_code
            == 429
        )
        assert len(list(limited.assets_dir.iterdir())) == 1


def test_server_sampling_defaults_and_limit(settings, image_bytes):
    configured = settings.model_copy(update={"max_frames": 4, "frame_interval_seconds": 10})
    with TestClient(create_app(configured, start_worker=False)) as client:
        job = client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)}).json()
        assert job["options"]["max_frames"] == 4
        assert job["options"]["frame_interval_seconds"] == 10
        result = client.post(
            "/api/v1/analyses",
            files={"file": ("file.png", image_bytes)},
            data={"options": json.dumps({"max_frames": 5})},
        )
        assert result.status_code == 422


def test_missing_detector_isolated(settings, image_bytes, monkeypatch):
    import app.services.worker as module

    async def broken(*args, **kwargs):
        raise RuntimeError("secret credentials must not surface")

    monkeypatch.setattr(module, "analyze_c2pa", broken)
    with TestClient(create_app(settings)) as client:
        job_id = client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)}).json()[
            "id"
        ]
        job = wait_complete(client, job_id)
        assert job["status"] == "completed"
        assert any(e["status"] == "error" for e in job["report"]["evidence"])
        assert "secret credentials" not in json.dumps(job)


def test_changed_stored_original_is_not_analyzed(settings, image_bytes):
    import asyncio

    with TestClient(create_app(settings, start_worker=False)) as client:
        job_id = client.post("/api/v1/analyses", files={"file": ("file.png", image_bytes)}).json()[
            "id"
        ]
        original = settings.assets_dir / job_id / "original"
        changed = bytearray(original.read_bytes())
        changed[-1] ^= 1
        original.write_bytes(changed)
        worker = client.app.state.worker
        assert client.app.state.database.claim() == job_id
        asyncio.run(worker.process(job_id))
        job = client.get(f"/api/v1/analyses/{job_id}").json()
        assert job["status"] == "failed"
        assert job["report"] is None
        assert "SHA-256" in job["error"]
