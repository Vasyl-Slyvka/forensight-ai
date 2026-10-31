"""Exercise upload, persistent completion, reporting and deletion on a running API."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
from pathlib import Path

import httpx
from PIL import Image


def smoke(base_url: str, timeout: float, media_file: Path | None = None) -> None:
    sample = io.BytesIO()
    Image.new("RGB", (80, 60), "#17394f").save(sample, format="PNG")
    payload = media_file.read_bytes() if media_file else sample.getvalue()
    filename = media_file.name if media_file else "smoke.png"
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=15, trust_env=False) as client:
        client.get("/api/v1/health").raise_for_status()
        client.get("/api/v1/providers").raise_for_status()
        response = client.post(
            "/api/v1/analyses",
            files={"file": (filename, payload, "application/octet-stream")},
            data={"options": json.dumps({"mode": "local", "detectors": ["diagnostics", "c2pa"]})},
        )
        response.raise_for_status()
        analysis_id = response.json()["id"]
        try:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                response = client.get(f"/api/v1/analyses/{analysis_id}")
                response.raise_for_status()
                analysis = response.json()
                if analysis["status"] in {"completed", "failed", "cancelled"}:
                    break
                time.sleep(0.3)
            else:
                raise AssertionError("analysis timed out")
            assert analysis["status"] == "completed", analysis.get("error")
            client.get(f"/api/v1/analyses/{analysis_id}/evidence").raise_for_status()
            response = client.get(f"/api/v1/analyses/{analysis_id}/report")
            response.raise_for_status()
            report = response.json()
            assert report["analysis_id"] == analysis_id
            assert report["media"]["sha256"] == hashlib.sha256(payload).hexdigest()
            history = client.get("/api/v1/analyses", params={"limit": 100}).json()
            assert analysis_id in {item["id"] for item in history["items"]}
            if report["media"]["modality"] == "video":
                assert any(
                    step["operation"] == "representative_frame"
                    for step in report["preprocessing_history"]
                )
            assert report["evidence"] and report["fusion"]["overall_assessment"]
            assert "not definitive proof" in report["disclaimer"]
            assert all(e["status"] == "completed" for e in report["evidence"]), report["evidence"]
            html = client.get(f"/api/v1/analyses/{analysis_id}/report", params={"format": "html"})
            html.raise_for_status()
            assert "text/html" in html.headers["content-type"]
            assert "not definitive proof" in html.text
            print(
                json.dumps(
                    {
                        "status": "passed",
                        "analysis_id": analysis_id,
                        "evidence_count": len(report["evidence"]),
                        "modality": report["media"]["modality"],
                        "assessment": report["fusion"]["overall_assessment"],
                    }
                )
            )
        finally:
            client.delete(f"/api/v1/analyses/{analysis_id}").raise_for_status()
            assert client.get(f"/api/v1/analyses/{analysis_id}").status_code == 404


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument(
        "--media-file",
        type=Path,
        help="Optional local supported fixture; defaults to an original procedural PNG",
    )
    args = parser.parse_args()
    smoke(args.base_url, args.timeout, args.media_file)
