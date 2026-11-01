import { useState } from "react";
import {
  Check,
  ChevronRight,
  HardDrive,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import type { Capabilities, Mode, Preferences } from "../types";
import { readable, Status } from "../components/ui";
import {
  frameLimit,
  normalizePreferences,
  samplingError,
} from "../preferences";

export function SettingsPage({
  capabilities,
  preferences,
  onSave,
}: {
  capabilities: Capabilities | null;
  preferences: Preferences;
  onSave: (p: Preferences) => boolean;
}) {
  const maximum = frameLimit(capabilities?.settings.max_frames);
  const [draft, setDraft] = useState(() =>
    normalizePreferences(preferences, maximum),
  );
  const [frames, setFrames] = useState(String(draft.max_frames));
  const [interval, setInterval] = useState(
    String(draft.frame_interval_seconds),
  );
  const [validationError, setValidationError] = useState("");
  const [saved, setSaved] = useState(false);
  const update = (p: Partial<Preferences>) => {
    setDraft((old) => ({ ...old, ...p }));
    setSaved(false);
  };
  const save = () => {
    const count = frames.trim() ? Number(frames) : NaN;
    const seconds = interval.trim() ? Number(interval) : NaN;
    const error = samplingError(count, seconds, maximum);
    setValidationError(error);
    if (error) return;
    setSaved(
      onSave({ ...draft, max_frames: count, frame_interval_seconds: seconds }),
    );
  };
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">WORKSPACE CONFIGURATION</div>
          <h1>Make the workflow yours.</h1>
          <p>
            Local preferences shape new analyses. Server policies keep resource
            use explicit.
          </p>
        </div>
        <button className="button primary" onClick={save}>
          <Check size={17} />
          {saved ? "Preferences saved" : "Save preferences"}
        </button>
      </div>
      {validationError && <p role="alert">{validationError}</p>}
      <div className="settings-grid">
        <div>
          <section className="panel settings-panel">
            <div className="panel-heading">
              <div>
                <h2>Analysis defaults</h2>
                <p>Stored in this browser. Applied to new jobs only.</p>
              </div>
              <SlidersHorizontal size={20} className="muted" />
            </div>
            <label className="setting-row">
              <span>
                <strong>Default operating mode</strong>
                <small>External modes require consent for every upload.</small>
              </span>
              <select
                value={draft.mode}
                onChange={(e) => update({ mode: e.target.value as Mode })}
              >
                <option value="local">Local only</option>
                <option value="hybrid">Hybrid</option>
                <option value="cloud">Cloud</option>
              </select>
            </label>
            <label className="setting-row">
              <span>
                <strong>Video sampling interval</strong>
                <small>Seconds between representative frames.</small>
              </span>
              <div className="number-field">
                <input
                  aria-label="Video sampling interval in seconds"
                  type="number"
                  min="1"
                  max="60"
                  step="any"
                  value={interval}
                  onChange={(e) => {
                    setInterval(e.target.value);
                    setSaved(false);
                  }}
                />
                <span>sec</span>
              </div>
            </label>
            <label className="setting-row">
              <span>
                <strong>Maximum sampled frames</strong>
                <small>
                  Frame inspection is not temporal deepfake detection.
                </small>
              </span>
              <div className="number-field">
                <input
                  aria-label="Maximum sampled frames"
                  type="number"
                  min="1"
                  max={maximum}
                  step="1"
                  value={frames}
                  onChange={(e) => {
                    setFrames(e.target.value);
                    setSaved(false);
                  }}
                />
                <span>frames</span>
              </div>
            </label>
            <h3 className="settings-subhead">Default detector selection</h3>
            {(capabilities?.providers ?? [])
              .filter((p) => p.capability_status !== "manual")
              .map((p) => (
                <label key={p.provider_id} className="setting-row">
                  <span>
                    <strong>{p.display_name}</strong>
                    <small>
                      {p.external
                        ? "External · consent and server configuration required"
                        : "Runs on your device"}{" "}
                      · {readable(p.capability_status)}
                    </small>
                  </span>
                  <input
                    type="checkbox"
                    checked={draft.detectors.includes(p.provider_id)}
                    disabled={
                      p.capability_status !== "available" &&
                      !draft.detectors.includes(p.provider_id)
                    }
                    onChange={(e) =>
                      update({
                        detectors: e.target.checked
                          ? [...draft.detectors, p.provider_id]
                          : draft.detectors.filter(
                              (id) => id !== p.provider_id,
                            ),
                      })
                    }
                  />
                </label>
              ))}
          </section>
          <section className="panel settings-panel">
            <div className="panel-heading">
              <div>
                <h2>Provider details</h2>
                <p>Availability is reported by the running backend.</p>
              </div>
            </div>
            {(capabilities?.providers ?? []).map((p) => (
              <details className="provider-detail" key={p.provider_id}>
                <summary>
                  <strong>{p.display_name}</strong>
                  <Status status={p.capability_status} />
                  <ChevronRight size={16} />
                </summary>
                <p>{p.description}</p>
                <ul>
                  {[...p.requirements, ...p.limitations].map((text, i) => (
                    <li key={i}>{text}</li>
                  ))}
                </ul>
              </details>
            ))}
          </section>
        </div>
        <div>
          <section className="panel settings-panel">
            <div className="panel-heading">
              <div>
                <h2>Server policy</h2>
                <p>Read-only environment configuration</p>
              </div>
              <ShieldCheck size={20} className="muted" />
            </div>
            <dl className="policy-dl">
              <dt>Media retention</dt>
              <dd>{capabilities?.settings.retention_hours ?? "—"} hours</dd>
              <dt>Upload limit</dt>
              <dd>{capabilities?.limits.max_upload_mb ?? "—"} MiB</dd>
              <dt>Duration limit</dt>
              <dd>
                {capabilities?.limits.max_duration_seconds ?? "—"} seconds
              </dd>
              <dt>Pixel limit</dt>
              <dd>{capabilities?.limits.max_pixels.toLocaleString() ?? "—"}</dd>
              <dt>External API use</dt>
              <dd>
                {capabilities?.settings.external_enabled
                  ? "Enabled by server"
                  : "Disabled by default"}
              </dd>
              <dt>Provider submission limit</dt>
              <dd>
                {capabilities?.settings.max_external_invocations ?? "—"} per
                analysis
              </dd>
              <dt>Extra watermark analysis</dt>
              <dd>
                {capabilities?.settings.watermark_enabled
                  ? "Opt-in permitted"
                  : "Disabled"}
              </dd>
            </dl>
            <div className="info-box">
              <HardDrive size={18} />
              <p>
                Set retention, budgets, credentials, and resource limits in the
                backend environment, then restart the service. API key values
                are never shown here.
              </p>
            </div>
          </section>
          <section className="panel settings-panel">
            <h2>Research, with context.</h2>
            <p className="muted">
              ForenSight is a single-user research application. Use localhost
              and human review for consequential decisions.
            </p>
            <p className="microcopy">
              A detected signal can establish a supported provenance claim. It
              cannot establish ownership, truth, malicious intent, or the
              identity of a creator.
            </p>
          </section>
        </div>
      </div>
    </>
  );
}
