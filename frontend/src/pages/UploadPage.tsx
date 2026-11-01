import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Fingerprint,
  Globe2,
  HardDrive,
  LoaderCircle,
  Search,
  ShieldCheck,
  ShieldQuestion,
  SlidersHorizontal,
  Upload,
  X,
} from "lucide-react";
import { api } from "../api";
import { normalizePreferences } from "../preferences";
import type { Analysis, Capabilities, Mode, Preferences } from "../types";
import { readable, size, MediaIcon, Badge, Status } from "../components/ui";

export function UploadPage({
  capabilities,
  preferences,
  connected,
  onCreated,
  onError,
}: {
  capabilities: Capabilities | null;
  preferences: Preferences;
  connected: boolean;
  onCreated: (a: Analysis) => void;
  onError: (s: string) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [dragging, setDragging] = useState(false);
  const [mode, setMode] = useState<Mode>(preferences.mode);
  const [detectors, setDetectors] = useState(preferences.detectors);
  const [consent, setConsent] = useState(false);
  const [watermark, setWatermark] = useState(false);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const limit = capabilities?.limits.max_upload_mb ?? 50;
  useEffect(() => {
    if (!file) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  const choose = (chosen?: File) => {
    if (!chosen) return;
    if (chosen.size > limit * 1024 * 1024) {
      onError(`This file exceeds the ${limit} MB upload limit.`);
      return;
    }
    setFile(chosen);
    setConsent(false);
    setWatermark(false);
    onError("");
  };
  const eligible = (capabilities?.providers ?? []).filter((p) =>
    mode === "local" ? !p.external : mode === "cloud" ? p.external : true,
  );
  const selected = eligible.filter(
    (p) =>
      p.capability_status === "available" && detectors.includes(p.provider_id),
  );
  const external = selected.filter((p) => p.external);
  const settings = capabilities?.settings as
    | (Capabilities["settings"] & {
        external_enabled?: boolean;
        watermark_enabled?: boolean;
      })
    | undefined;
  const toggle = (id: string) => {
    setDetectors((current) =>
      current.includes(id) ? current.filter((x) => x !== id) : [...current, id],
    );
    setConsent(false);
    setWatermark(false);
  };
  const submit = async () => {
    if (!file) return;
    setBusy(true);
    onError("");
    try {
      const sampling = normalizePreferences(
        preferences,
        capabilities?.settings.max_frames,
      );
      const a = await api.create(file, {
        mode,
        detectors: selected.map((p) => p.provider_id),
        external_consent: consent && mode !== "local",
        watermark_consent:
          watermark &&
          consent &&
          mode !== "local" &&
          external.some((provider) => provider.provider_id === "resemble"),
        frame_interval_seconds: sampling.frame_interval_seconds,
        max_frames: sampling.max_frames,
      });
      onCreated(a);
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">NEW INVESTIGATION</div>
          <h1>Start with the original.</h1>
          <p>Upload media and choose the evidence you want to inspect.</p>
        </div>
        <Badge tone="mint">
          <ShieldCheck size={12} />
          Local by default
        </Badge>
      </div>
      <div className="upload-grid">
        <div>
          <section className="panel upload-panel">
            <div className="panel-heading">
              <h2>
                <span className="step-number">01</span>Choose media
              </h2>
              <span className="muted">Up to {limit} MB</span>
            </div>
            <input
              ref={input}
              className="visually-hidden"
              type="file"
              aria-label="Choose media file"
              accept="image/png,image/jpeg,image/webp,audio/wav,audio/mpeg,audio/flac,audio/aac,audio/ogg,.opus,video/mp4,video/quicktime,video/webm"
              onChange={(e) => choose(e.target.files?.[0])}
            />
            {!file ? (
              <button
                className={`dropzone ${dragging ? "dragging" : ""}`}
                onClick={() => input.current?.click()}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  choose(e.dataTransfer.files[0]);
                }}
              >
                <span className="upload-icon">
                  <Upload size={29} strokeWidth={1.4} />
                </span>
                <strong>Drop your media here</strong>
                <span>
                  or <b>browse files</b> on your device
                </span>
                <small>
                  PNG, JPEG, WebP · WAV, MP3, FLAC, AAC, Opus · MP4, MOV, WebM
                </small>
              </button>
            ) : (
              <div className="selected-file">
                <div className="file-preview">
                  {file.type.startsWith("image/") ? (
                    <img
                      src={preview || undefined}
                      alt="Selected media preview"
                    />
                  ) : file.type.startsWith("audio/") ? (
                    <audio src={preview || undefined} controls />
                  ) : file.type.startsWith("video/") ? (
                    <video src={preview || undefined} controls />
                  ) : (
                    <Fingerprint size={48} />
                  )}
                </div>
                <div className="file-details">
                  <span className="media-icon">
                    <MediaIcon modality={file.type.split("/")[0]} />
                  </span>
                  <div>
                    <strong>{file.name}</strong>
                    <small>
                      {size(file.size)} ·{" "}
                      {file.type || "Type checked by server"}
                    </small>
                  </div>
                  <button
                    className="icon-button"
                    aria-label="Remove selected media"
                    onClick={() => setFile(null)}
                  >
                    <X size={18} />
                  </button>
                </div>
                <p className="microcopy">
                  The server verifies file content, dimensions, duration, and a
                  SHA-256 hash after upload. Your filename is not trusted as a
                  file type.
                </p>
              </div>
            )}
          </section>
          <section className="panel detector-panel">
            <div className="panel-heading">
              <h2>
                <span className="step-number">02</span>Select checks
              </h2>
              <SlidersHorizontal size={17} className="muted" />
            </div>
            <div className="mode-tabs" role="group" aria-label="Analysis mode">
              {(["local", "hybrid", "cloud"] as const).map((m) => (
                <button
                  key={m}
                  className={mode === m ? "active" : ""}
                  aria-pressed={mode === m}
                  onClick={() => {
                    setMode(m);
                    setConsent(false);
                    setWatermark(false);
                  }}
                >
                  {m === "local" ? (
                    <HardDrive size={15} />
                  ) : (
                    <Globe2 size={15} />
                  )}
                  {readable(m)}
                </button>
              ))}
            </div>
            <p className="microcopy">
              {mode === "local"
                ? "All selected checks run on your device. This mode makes no external API requests."
                : "Only explicitly selected external providers receive your original media. Credentials and server opt-in are required."}
            </p>
            <div className="detector-list">
              {eligible.map((p) => {
                const enabled = p.capability_status === "available";
                return (
                  <label
                    className={`detector-option ${!enabled ? "disabled" : ""}`}
                    key={p.provider_id}
                  >
                    <input
                      type="checkbox"
                      checked={enabled && detectors.includes(p.provider_id)}
                      disabled={!enabled}
                      onChange={() => toggle(p.provider_id)}
                    />
                    <div>
                      <div className="detector-title">
                        <strong>{p.display_name}</strong>
                        <Status status={p.capability_status} />
                      </div>
                      <p>{p.description}</p>
                      <small>
                        {p.external
                          ? "Original file sent externally · requests may be billable"
                          : "Local processing"}
                        {p.requirements.length
                          ? ` · ${p.requirements.join("; ")}`
                          : ""}
                      </small>
                    </div>
                  </label>
                );
              })}
            </div>
            {eligible.length === 0 && (
              <p className="empty-inline">
                No provider capabilities loaded. Connect the backend to
                continue.
              </p>
            )}
            {mode !== "local" && (
              <div className="consent-box">
                <div className="consent-heading">
                  <Globe2 size={18} />
                  <strong>External processing & costs</strong>
                </div>
                <p>
                  {external.length
                    ? `Selected providers: ${external.map((p) => p.display_name).join(", ")}. They will receive the original uploaded file for their documented detection capabilities.`
                    : "Select an available external provider above. External analysis is disabled on the server by default."}
                </p>
                {settings?.external_enabled === false && (
                  <p className="warning-text">
                    Server policy currently disables external API use.
                  </p>
                )}
                <label>
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => {
                      setConsent(e.target.checked);
                      if (!e.target.checked) setWatermark(false);
                    }}
                  />
                  I consent to sharing this file with the selected providers and
                  any applicable API charges.
                </label>
                {external.some((p) => p.provider_id === "resemble") && (
                  <label>
                    <input
                      type="checkbox"
                      checked={watermark}
                      disabled={
                        !consent || settings?.watermark_enabled === false
                      }
                      onChange={(e) => setWatermark(e.target.checked)}
                    />
                    Enable additional Resemble watermark analysis. This can
                    incur extra charges and requires server opt-in.
                  </label>
                )}
              </div>
            )}
          </section>
        </div>
        <aside className="upload-summary panel">
          <div className="summary-icon">
            <Fingerprint size={29} />
          </div>
          <h2>Your analysis plan</h2>
          <p className="muted">
            A transparent record of the checks performed and what they can tell
            you.
          </p>
          <dl>
            <dt>Operating mode</dt>
            <dd>{readable(mode)}</dd>
            <dt>Selected checks</dt>
            <dd>{selected.length}</dd>
            <dt>Data transmission</dt>
            <dd>
              {external.length
                ? `${external.length} external provider(s)`
                : "Local only"}
            </dd>
            <dt>Frame interval</dt>
            <dd>{preferences.frame_interval_seconds}s</dd>
            <dt>Frame sample limit</dt>
            <dd>
              {Math.min(
                preferences.max_frames,
                capabilities?.settings.max_frames ?? preferences.max_frames,
              )}
            </dd>
            <dt>Server retention</dt>
            <dd>{capabilities?.settings.retention_hours ?? "—"} hours</dd>
          </dl>
          <div className="info-box">
            <ShieldQuestion size={18} />
            <p>
              Technical diagnostics are not deepfake classifiers. An absent
              signal does not establish authenticity.
            </p>
          </div>
          <button
            className="button primary full-width"
            disabled={
              !connected ||
              !file ||
              !selected.length ||
              busy ||
              (external.length > 0 &&
                (!consent || settings?.external_enabled === false))
            }
            onClick={() => void submit()}
          >
            {busy ? (
              <LoaderCircle className="spin" size={17} />
            ) : (
              <Search size={17} />
            )}
            {busy ? "Uploading & validating…" : "Analyze media"}
            {!busy && <ArrowRight size={16} />}
          </button>
          <p className="microcopy center">
            {file
              ? selected.length
                ? `${file.name} · ${size(file.size)}`
                : "Select at least one available check to continue."
              : "Choose a file to begin"}
          </p>
        </aside>
      </div>
    </>
  );
}
