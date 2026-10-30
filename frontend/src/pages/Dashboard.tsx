import {
  Activity,
  ArrowRight,
  AudioLines,
  ChevronRight,
  Database,
  FileImage,
  FileVideo,
  Fingerprint,
  FolderClock,
  Globe2,
  HardDrive,
  LoaderCircle,
  Plus,
  ShieldCheck,
  ShieldQuestion,
  Upload,
} from "lucide-react";
import type { History, Provider } from "../types";
import { readable, date, MediaIcon, Badge, Status } from "../components/ui";

export function Dashboard({
  history,
  providers,
  loading,
  onNew,
  onHistory,
  onOpen,
}: {
  history: History;
  providers: Provider[];
  loading: boolean;
  onNew: () => void;
  onHistory: () => void;
  onOpen: (id: string) => void;
}) {
  const completed = history.items.filter(
    (a) => a.status === "completed",
  ).length;
  const available = providers.filter(
    (p) => p.capability_status === "available",
  );
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">
            <span className="small-line" />
            YOUR VERIFICATION WORKSPACE
          </div>
          <h1>Media evidence, in focus.</h1>
          <p>
            Inspect provenance. Understand signals. Make informed decisions.
          </p>
        </div>
        <button className="button primary" onClick={onNew}>
          <Plus size={17} />
          New analysis
        </button>
      </div>
      <div className="stats-grid">
        <Stat
          label="Stored analyses"
          value={history.total}
          icon={<Database size={20} />}
          note="All analyses in this workspace"
        />
        <Stat
          label="Completed recently"
          value={completed}
          icon={<ShieldCheck size={20} />}
          note={`Within ${history.items.length} loaded analyses`}
        />
        <Stat
          label="Available providers"
          value={available.length}
          icon={<Activity size={20} />}
          note={`${providers.length} registered capabilities`}
        />
        <Stat
          label="Operating principle"
          value="Local first"
          icon={<HardDrive size={20} />}
          note="External analysis requires your consent"
        />
      </div>
      <div className="media-breakdown" aria-label="Media in loaded analyses">
        <span>Media in loaded analyses</span>
        {[
          { kind: "image", label: "Images", Icon: FileImage },
          { kind: "audio", label: "Audio", Icon: AudioLines },
          { kind: "video", label: "Videos", Icon: FileVideo },
        ].map(({ kind, label, Icon }) => (
          <span key={kind}>
            <Icon size={14} />
            <strong>
              {history.items.filter((a) => a.media?.modality === kind).length}
            </strong>
            {label}
          </span>
        ))}
      </div>
      <div className="dashboard-grid">
        <section className="panel new-analysis-panel">
          <div className="panel-kicker">START AN INVESTIGATION</div>
          <div className="scan-art" aria-hidden="true">
            <div className="scan-corner top-left" />
            <div className="scan-corner top-right" />
            <Fingerprint size={66} strokeWidth={1} />
            <div className="scan-beam" />
            <div className="scan-corner bottom-left" />
            <div className="scan-corner bottom-right" />
          </div>
          <h2>Follow the evidence.</h2>
          <p>
            Upload an image, audio recording, or video to inspect the signals
            available in the original file.
          </p>
          <button className="button primary" onClick={onNew}>
            <Upload size={17} />
            Upload media
            <ArrowRight size={16} />
          </button>
          <div className="format-list">
            <span>
              <FileImage size={14} /> Images
            </span>
            <span>
              <AudioLines size={14} /> Audio
            </span>
            <span>
              <FileVideo size={14} /> Video
            </span>
          </div>
        </section>
        <section className="panel recent-panel">
          <div className="panel-heading">
            <div>
              <h2>Recent analyses</h2>
              <p>Your latest media investigations</p>
            </div>
            <button className="text-button" onClick={onHistory}>
              View all <ArrowRight size={14} />
            </button>
          </div>
          {loading ? (
            <div className="empty-state">
              <LoaderCircle className="spin" size={24} />
              <p>Connecting to your workspace…</p>
            </div>
          ) : history.items.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">
                <FolderClock size={28} />
              </div>
              <h3>A clean casebook.</h3>
              <p>
                Your analyses will appear here after you upload media.
                <br />
                Reports and evidence stay in your local workspace.
              </p>
              <button className="text-button" onClick={onNew}>
                Create your first analysis <ArrowRight size={14} />
              </button>
            </div>
          ) : (
            <div className="recent-list">
              {history.items.slice(0, 5).map((a) => (
                <button
                  className="recent-item"
                  key={a.id}
                  onClick={() => onOpen(a.id)}
                >
                  <span className={`media-icon ${a.media?.modality}`}>
                    <MediaIcon modality={a.media?.modality} />
                  </span>
                  <span className="recent-name">
                    {a.filename}
                    <small>
                      {date(a.created_at)} · {readable(a.media?.modality)}
                    </small>
                  </span>
                  <Status status={a.status} />
                  <ChevronRight size={16} />
                </button>
              ))}
            </div>
          )}
        </section>
      </div>
      <div className="section-heading">
        <div>
          <h2>Analysis capabilities</h2>
          <p>A transparent view of what your environment can actually run.</p>
        </div>
        <Badge>LIVE AVAILABILITY</Badge>
      </div>
      <div className="provider-grid">
        {providers.length ? (
          providers.map((provider) => (
            <ProviderCard key={provider.provider_id} provider={provider} />
          ))
        ) : (
          <div className="panel placeholder-panel">
            {loading
              ? "Loading provider capabilities…"
              : "Connect the backend to inspect provider availability."}
          </div>
        )}
      </div>
      <div className="principle-banner">
        <ShieldQuestion size={25} />
        <div>
          <strong>Signals are evidence. Absence is not proof.</strong>
          <p>
            Missing watermarks or credentials do not establish that content is
            human-created. ForenSight keeps provenance, classifier output, and
            technical diagnostics separate.
          </p>
        </div>
        <span className="principle-label">OUR METHODOLOGY</span>
      </div>
    </>
  );
}

function Stat({
  label,
  value,
  icon,
  note,
}: {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  note: string;
}) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon">{icon}</span>
      </div>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}

function ProviderCard({ provider }: { provider: Provider }) {
  return (
    <article className="panel provider-card">
      <div className="provider-top">
        <span className={`provider-icon ${provider.external ? "cloud" : ""}`}>
          {provider.external ? (
            <Globe2 size={20} />
          ) : provider.provider_id === "c2pa" ? (
            <Fingerprint size={20} />
          ) : (
            <Activity size={20} />
          )}
        </span>
        <Status status={provider.capability_status} />
      </div>
      <h3>{provider.display_name}</h3>
      <p>{provider.description}</p>
      <div className="provider-bottom">
        <span>
          {provider.external ? "EXTERNAL PROVIDER" : "ON YOUR DEVICE"}
        </span>
        <span>{provider.supported_modalities.join(" · ")}</span>
      </div>
    </article>
  );
}
