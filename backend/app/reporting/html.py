import html
import json

from app.schemas import Report


def render_html(report: Report, filename: str) -> str:
    def esc(value: object) -> str:
        return html.escape(str(value), quote=True)

    evidence = "".join(
        f"<article><h3>{esc(item.provider_id)} · {esc(item.detector_id)}</h3>"
        f"<p>{esc(item.status)} / {esc(item.finding)}</p><p>{esc(item.summary)}</p>"
        f"<p>Signal: {esc(item.signal_type)} · Group: {esc(item.evidence_group)}</p>"
        f"<pre>{esc(json.dumps(item.model_dump(mode='json'), indent=2, ensure_ascii=False))}</pre></article>"
        for item in report.evidence
    )
    limitations = "".join(f"<li>{esc(item)}</li>" for item in report.fusion.limitations)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ForenSight report</title>
<style>body{{font:15px/1.6 system-ui;max-width:1000px;margin:40px auto;padding:0 24px;color:#142234}}
h1{{color:#086b83}}article{{border-top:1px solid #cbd5e1;padding:16px 0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px;background:#f1f5f9;padding:16px}}
.notice{{border-left:4px solid #086b83;padding:16px;background:#eaf7fa}}@media print{{body{{margin:0}}article{{break-inside:avoid}}}}</style></head><body>
<h1>ForenSight / Evidence report</h1><p>{esc(filename)} · {esc(report.created_at)}</p>
<p>Analysis {esc(report.analysis_id)} · Schema {esc(report.schema_version)}</p>
<p class="notice">{esc(report.disclaimer)}</p>
<h2>{esc(" · ".join(report.fusion.overall_assessment))}</h2>
<p>{esc(report.fusion.uncertainty)}</p><p>SHA-256: {esc(report.media.sha256)}</p>
<p>Origin: {esc(report.fusion.ai_origin_evidence)}<br>Manipulation: {esc(report.fusion.manipulation_evidence)}<br>
Provenance: {esc(report.fusion.provenance_integrity)}<br>Cross-modal: {esc(report.fusion.cross_modal_consistency)}</p>
<h2>Evidence</h2>{evidence}<h2>Preprocessing</h2><pre>{esc(json.dumps(report.preprocessing_history, indent=2))}</pre>
<h2>Limitations</h2><ul>{limitations}</ul><p>Processing time: {report.execution_time_ms:.0f} ms</p>
<p>Print this document using your browser's Print command. Raw reports can contain sensitive metadata.</p>
</body></html>"""
