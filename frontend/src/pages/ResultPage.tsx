import { useState } from "react";
import {
  ArrowDownToLine,
  ArrowRight,
  Check,
  ChevronRight,
  Clock3,
  Fingerprint,
  HardDrive,
  LoaderCircle,
  Plus,
  Search,
  ShieldQuestion,
  Trash2,
} from "lucide-react";
import { api } from "../api";
import type { Analysis, Evidence } from "../types";
import {
  disclaimer,
  readable,
  size,
  date,
  ongoing,
  Badge,
  Status,
} from "../components/ui";

export function ResultPage({
  analysis: a,
  onDelete,
  onCancel,
  onNew,
}: {
  analysis: Analysis;
  onDelete: () => void;
  onCancel: () => void;
  onNew: () => void;
}) {
  const report = a.report;
  const media = report?.media ?? a.media;
  const [tab, setTab] = useState<"overview" | "evidence" | "technical">(
    "overview",
  );
  const percent = Math.max(0, Math.min(100, a.progress));
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">INVESTIGATION · {a.id.slice(0, 8)}</div>
          <h1 className="result-filename">{a.filename}</h1>
          <p>
            {date(a.created_at)}
            <span className="separator">/</span>
            {readable(media?.modality)}
            <span className="separator">/</span>
            {media ? size(media.size_bytes) : "Pending validation"}
          </p>
        </div>
        <div className="heading-actions">
          <button className="button secondary" onClick={onNew}>
            <Plus size={16} />
            New analysis
          </button>
          {report && (
            <a
              className="button primary"
              href={api.reportUrl(a.id, "json")}
              download
            >
              <ArrowDownToLine size={16} />
              JSON report
            </a>
          )}
        </div>
      </div>
      {ongoing(a) && (
        <section className="panel progress-panel" aria-live="polite">
          <div className="progress-heading">
            <LoaderCircle className="spin" size={23} />
            <div>
              <h2>
                {a.status === "queued"
                  ? "Waiting for the analysis worker"
                  : "Following the evidence…"}
              </h2>
              <p>
                {readable(a.stage)} · {Math.round(percent)}% of processing
                stages
              </p>
            </div>
            {a.status === "queued" && (
              <button className="button secondary small" onClick={onCancel}>
                Cancel queued job
              </button>
            )}
          </div>
          <div
            className="progress-track"
            role="progressbar"
            aria-label="Analysis processing progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={percent}
          >
            <span style={{ width: `${percent}%` }} />
          </div>
          <p className="microcopy">
            Progress measures processing only. It is not an authenticity or
            detection score. An external request already in progress cannot be
            recalled.
          </p>
        </section>
      )}
      {a.status === "failed" && (
        <div className="error-banner" role="alert">
          <ShieldQuestion size={20} />
          <div>
            <strong>Analysis could not complete.</strong>
            <p>
              {a.error ??
                "The worker did not produce a report. No authenticity conclusion is available."}
            </p>
          </div>
        </div>
      )}
      {a.status === "cancelled" && (
        <div className="connection-banner">
          This job was cancelled. No analysis conclusion is available.
        </div>
      )}
      <div className="result-meta-strip">
        <span>
          <Status status={a.status} />
        </span>
        <span>
          <HardDrive size={14} />
          {readable(a.mode)} mode
        </span>
        <span>
          <Clock3 size={14} />
          {report
            ? `${(report.execution_time_ms / 1000).toFixed(2)}s processing`
            : "Processing pending"}
        </span>
        <span>
          <Fingerprint size={14} />
          SHA-256 recorded
        </span>
        {report && (
          <a
            href={api.reportUrl(a.id, "html")}
            target="_blank"
            rel="noreferrer"
          >
            Printable report <ArrowRight size={14} />
          </a>
        )}
      </div>
      {report && (
        <>
          <div className="result-tabs" role="group" aria-label="Result section">
            {(["overview", "evidence", "technical"] as const).map((t) => (
              <button
                key={t}
                className={t === tab ? "active" : ""}
                aria-pressed={t === tab}
                onClick={() => setTab(t)}
              >
                {t === "overview"
                  ? "Evidence summary"
                  : t === "evidence"
                    ? `Evidence explorer (${report.evidence.length})`
                    : "Technical record"}
              </button>
            ))}
          </div>
          {tab === "overview" && (
            <>
              <section className="panel assessment-panel">
                <div className="assessment-icon">
                  <ShieldQuestion size={32} />
                </div>
                <div>
                  <div className="eyebrow">OVERALL ASSESSMENT</div>
                  {report.fusion.overall_assessment.map((s) => (
                    <h2 key={s}>{readable(s)}</h2>
                  ))}
                  <p>{report.fusion.uncertainty}</p>
                </div>
              </section>
              <div className="dimensions-grid">
                {[
                  ["AI-origin evidence", report.fusion.ai_origin_evidence],
                  [
                    "Manipulation evidence",
                    report.fusion.manipulation_evidence,
                  ],
                  ["Provenance integrity", report.fusion.provenance_integrity],
                  [
                    "Cross-modal consistency",
                    report.fusion.cross_modal_consistency,
                  ],
                ].map(([label, finding]) => (
                  <div className="panel dimension-card" key={label}>
                    <span>{label}</span>
                    <strong>{readable(finding)}</strong>
                  </div>
                ))}
              </div>
              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h2>Detector findings</h2>
                    <p>
                      Each signal is preserved with its method and limitations.
                    </p>
                  </div>
                  <button
                    className="text-button"
                    onClick={() => setTab("evidence")}
                  >
                    Explore evidence <ArrowRight size={14} />
                  </button>
                </div>
                <EvidenceList evidence={report.evidence} compact />
              </section>
              <section className="panel limitations-panel">
                <h2>
                  <ShieldQuestion size={19} />
                  Uncertainty & limitations
                </h2>
                <ul>
                  {report.fusion.limitations.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
                <p>{report.disclaimer || disclaimer}</p>
              </section>
            </>
          )}
          {tab === "evidence" && (
            <>
              <div className="section-heading">
                <div>
                  <h2>Inspect the source of every finding.</h2>
                  <p>
                    Raw results, dependencies, transformations, and detector
                    errors remain visible.
                  </p>
                </div>
              </div>
              <section className="panel">
                <EvidenceList evidence={report.evidence} />
              </section>
              <section className="panel technical-panel">
                <h2>Dependency groups</h2>
                <p>
                  Findings about the same underlying signal are grouped instead
                  of counted as independent votes.
                </p>
                <pre
                  tabIndex={0}
                  role="region"
                  aria-label="Dependency group details"
                >
                  {JSON.stringify(report.fusion.groups, null, 2)}
                </pre>
              </section>
            </>
          )}
          {tab === "technical" && (
            <div className="technical-grid">
              <section className="panel technical-panel">
                <h2>Original asset</h2>
                <dl className="technical-dl">
                  <dt>SHA-256</dt>
                  <dd className="mono break-all">{media?.sha256}</dd>
                  <dt>Content type</dt>
                  <dd>{media?.mime_type}</dd>
                  <dt>Size</dt>
                  <dd>{media?.size_bytes.toLocaleString()} bytes</dd>
                  <dt>Schema version</dt>
                  <dd>{report.schema_version}</dd>
                  <dt>Analysis ID</dt>
                  <dd className="mono break-all">{a.id}</dd>
                </dl>
                <h3>Extracted metadata</h3>
                <pre
                  tabIndex={0}
                  role="region"
                  aria-label="Extracted media metadata"
                >
                  {JSON.stringify(media?.metadata, null, 2)}
                </pre>
              </section>
              <section className="panel technical-panel">
                <h2>Preprocessing history</h2>
                <p>
                  Evidence from derived assets is distinguished from evidence
                  checked against the original.
                </p>
                <pre
                  tabIndex={0}
                  role="region"
                  aria-label="Media preprocessing history"
                >
                  {JSON.stringify(report.preprocessing_history, null, 2)}
                </pre>
                <h3>Execution options</h3>
                <pre
                  tabIndex={0}
                  role="region"
                  aria-label="Analysis execution options"
                >
                  {JSON.stringify(a.options, null, 2)}
                </pre>
              </section>
            </div>
          )}
        </>
      )}
      {!ongoing(a) && (
        <div className="result-bottom">
          <span className="mono muted">{a.id}</span>
          <button className="text-button danger" onClick={onDelete}>
            <Trash2 size={15} />
            Delete analysis & stored media
          </button>
        </div>
      )}
    </>
  );
}

function EvidenceList({
  evidence,
  compact = false,
}: {
  evidence: Evidence[];
  compact?: boolean;
}) {
  if (!evidence.length)
    return <p className="empty-inline">No detector evidence was returned.</p>;
  return (
    <div className="evidence-list">
      {evidence.map((e) => (
        <details className="evidence-item" key={e.evidence_id}>
          <summary>
            <span
              className={`evidence-symbol ${e.finding === "detected" ? "detected" : ""}`}
            >
              {e.status === "error" ? (
                <ShieldQuestion size={18} />
              ) : e.finding === "detected" ? (
                <Check size={18} />
              ) : (
                <Search size={18} />
              )}
            </span>
            <span className="evidence-summary">
              <strong>{e.detector_id}</strong>
              <span>{e.summary}</span>
              <small>
                {readable(e.signal_type)} · {e.provider_id} ·{" "}
                {e.execution_time_ms.toFixed(0)} ms
              </small>
            </span>
            <Badge
              tone={
                e.finding === "detected"
                  ? "blue"
                  : e.finding === "error"
                    ? "red"
                    : "neutral"
              }
            >
              {readable(e.finding)}
            </Badge>
            <ChevronRight className="details-chevron" size={17} />
          </summary>
          <div className="evidence-detail">
            <dl>
              <dt>Execution status</dt>
              <dd>{readable(e.status)}</dd>
              <dt>Detector version</dt>
              <dd>{e.detector_version}</dd>
              <dt>Signal group</dt>
              <dd>{e.evidence_group}</dd>
              <dt>Issuer</dt>
              <dd>{e.issuer ?? "Not identified"}</dd>
              <dt>Model</dt>
              <dd>{e.model_identifier ?? "Not identified"}</dd>
              <dt>Raw score</dt>
              <dd>{e.raw_score ?? "Not supplied"}</dd>
              <dt>Score semantics</dt>
              <dd>{e.score_semantics ?? "No numerical classifier score"}</dd>
              <dt>Calibration</dt>
              <dd>{readable(e.calibration_status)}</dd>
              <dt>Timestamp range</dt>
              <dd>
                {e.timestamp_range
                  ? JSON.stringify(e.timestamp_range)
                  : "Original asset / not time-bound"}
              </dd>
              <dt>Source SHA-256</dt>
              <dd className="mono break-all">{e.source_asset_hash}</dd>
              <dt>Derived SHA-256</dt>
              <dd className="mono break-all">
                {e.derived_asset_hash ?? "Original asset"}
              </dd>
            </dl>
            {e.error && <div className="error-banner">{e.error}</div>}
            <h4>Underlying result</h4>
            <pre
              tabIndex={0}
              role="region"
              aria-label="Underlying detector result"
            >
              {JSON.stringify(e.details, null, 2)}
            </pre>
            {!compact && (
              <>
                <h4>Preprocessing</h4>
                <pre
                  tabIndex={0}
                  role="region"
                  aria-label="Detector preprocessing history"
                >
                  {JSON.stringify(e.preprocessing_history, null, 2)}
                </pre>
                <h4>Raw response reference</h4>
                <p className="mono">
                  {e.raw_response_reference ??
                    "See normalized underlying result above."}
                </p>
              </>
            )}
          </div>
        </details>
      ))}
    </div>
  );
}
