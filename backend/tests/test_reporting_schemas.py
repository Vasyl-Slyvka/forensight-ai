import pytest
from pydantic import ValidationError

from app.fusion import fuse
from app.reporting.html import render_html
from app.schemas import Evidence, MediaAsset, Report


def evidence(**changes):
    return Evidence.model_validate(
        {
            "provider_id": "test",
            "detector_id": "test",
            "modality": "image",
            "signal_type": "diagnostic",
            "status": "completed",
            "finding": "not_detected",
            "summary": "<script>evil()</script>",
            "source_asset_hash": "a" * 64,
            "evidence_group": "test",
        }
        | changes
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "unavailable", "finding": "not_detected"},
        {"status": "completed", "finding": "error"},
        {"timestamp_range": [5, 1]},
        {"timestamp_range": [-1, 5]},
        {"timestamp_range": [0, float("inf")]},
        {"raw_score": float("nan")},
        {"source_asset_hash": "not-a-hash"},
    ],
)
def test_invalid_evidence_rejected(changes):
    with pytest.raises(ValidationError):
        evidence(**changes)


def test_report_serialization_and_html_escape():
    item = evidence()
    report = Report(
        analysis_id="test",
        media=MediaAsset(modality="image", mime_type="image/png", size_bytes=5, sha256="a" * 64),
        evidence=[item],
        fusion=fuse([item]),
        execution_time_ms=2,
    )
    assert Report.model_validate_json(report.model_dump_json()) == report
    html = render_html(report, '<img src=x onerror="evil()">')
    assert "<script>" not in html
    assert "<img" not in html
    assert "&lt;script&gt;" in html
