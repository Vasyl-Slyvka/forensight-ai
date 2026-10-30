import { useCallback, useEffect, useState } from "react";
import {
  ChevronRight,
  CircleHelp,
  Fingerprint,
  FolderClock,
  HardDrive,
  LayoutDashboard,
  Menu,
  Plus,
  Settings2,
  ShieldCheck,
  ShieldQuestion,
  X,
} from "lucide-react";
import { api } from "./api";
import type { Analysis, Capabilities, History, Preferences } from "./types";
import { disclaimer, ongoing, Badge } from "./components/ui";
import { Dashboard } from "./pages/Dashboard";
import { UploadPage } from "./pages/UploadPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ResultPage } from "./pages/ResultPage";
import { SettingsPage } from "./pages/SettingsPage";

type Page = "dashboard" | "upload" | "history" | "settings" | "result";

const defaults: Preferences = {
  mode: "local",
  detectors: ["diagnostics", "c2pa"],
  frame_interval_seconds: 5,
  max_frames: 12,
};
const labels: Record<Page, string> = {
  dashboard: "Overview",
  upload: "New analysis",
  history: "Analysis history",
  settings: "Settings",
  result: "Analysis results",
};

function loadPreferences(): Preferences {
  try {
    return {
      ...defaults,
      ...JSON.parse(localStorage.getItem("forensight-preferences") ?? "{}"),
    };
  } catch {
    return defaults;
  }
}

export default function App() {
  const [page, setPage] = useState<Page>("dashboard");
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [history, setHistory] = useState<History>({
    items: [],
    total: 0,
    limit: 20,
    offset: 0,
  });
  const [active, setActive] = useState<Analysis | null>(null);
  const [preferences, setPreferences] = useState<Preferences>(loadPreferences);
  const [error, setError] = useState("");
  const [connected, setConnected] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const [loading, setLoading] = useState(true);
  const refresh = useCallback(async (offset = 0) => {
    try {
      const [caps, rows] = await Promise.all([
        api.capabilities(),
        api.history(offset),
      ]);
      setCapabilities(caps);
      setHistory(rows);
      setConnected(true);
    } catch (e) {
      setConnected(false);
      setError(
        e instanceof Error
          ? e.message
          : "Cannot connect to the analysis service.",
      );
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    void refresh();
  }, [refresh]);
  useEffect(() => {
    const timer = window.setInterval(() => {
      if (document.hidden) return;
      void refresh(history.offset);
    }, 6000);
    return () => window.clearInterval(timer);
  }, [refresh, history.offset]);
  useEffect(() => {
    if (!active || !ongoing(active)) return;
    const timer = window.setInterval(() => {
      void api
        .analysis(active.id)
        .then(setActive)
        .catch((e: Error) => setError(e.message));
    }, 1500);
    return () => window.clearInterval(timer);
  }, [active]);
  const navigate = (next: Page) => {
    setPage(next);
    setMobileNav(false);
    setError("");
    if (next === "dashboard") void refresh(0);
  };
  const openAnalysis = async (id: string) => {
    try {
      setActive(await api.analysis(id));
      navigate("result");
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const save = (next: Preferences) => {
    setPreferences(next);
    localStorage.setItem("forensight-preferences", JSON.stringify(next));
  };
  const remove = async (id: string) => {
    if (
      !window.confirm(
        "Delete this analysis, its report, and stored media? This cannot be undone.",
      )
    )
      return;
    try {
      await api.remove(id);
      if (active?.id === id) {
        setActive(null);
        navigate("history");
      }
      await refresh(history.offset);
    } catch (e) {
      setError((e as Error).message);
    }
  };
  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? "is-open" : ""}`}>
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            navigate("dashboard");
          }}
        >
          <span className="brand-mark">
            <Fingerprint size={25} />
          </span>
          <span>
            ForenSight<span className="brand-sub">MEDIA INTELLIGENCE</span>
          </span>
        </a>
        <div className="workspace">
          <span className="workspace-avatar">L</span>
          <div>
            Local workspace<small>Personal environment</small>
          </div>
          <Badge tone="mint">local</Badge>
        </div>
        <div className="nav-label">WORKSPACE</div>
        <nav aria-label="Main navigation">
          {(
            [
              { page: "dashboard", icon: LayoutDashboard },
              { page: "upload", icon: Plus },
              { page: "history", icon: FolderClock },
              { page: "settings", icon: Settings2 },
            ] as const
          ).map(({ page: target, icon: Icon }) => (
            <button
              key={target}
              className={`nav-item ${page === target ? "selected" : ""}`}
              onClick={() => navigate(target)}
            >
              <Icon size={18} />
              {labels[target]}
              {target === "history" && (
                <span className="nav-count">{history.total}</span>
              )}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="privacy-card">
            <ShieldCheck size={21} />
            <strong>Evidence over assumptions.</strong>
            <p>
              No invented confidence scores. Every conclusion links to its
              underlying evidence.
            </p>
          </div>
          <div className="service-state">
            <span className={`connection-dot ${connected ? "online" : ""}`} />
            {connected ? "Analysis service connected" : "Service disconnected"}
            <span>v0.1</span>
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumbs">
            <button
              className="mobile-menu icon-button"
              aria-label="Toggle navigation"
              onClick={() => setMobileNav(!mobileNav)}
            >
              <Menu size={20} />
            </button>
            <span>Workspace</span>
            <ChevronRight size={14} />
            <strong>{labels[page]}</strong>
          </div>
          <div className="topbar-right">
            <span className="environment">
              <HardDrive size={14} /> Local-first analysis
            </span>
            <a
              className="icon-button"
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noreferrer"
              title="Open API documentation"
              aria-label="Open API documentation"
            >
              <CircleHelp size={19} />
            </a>
            <div className="user-avatar">FS</div>
          </div>
        </header>
        <main>
          {error && (
            <div className="error-banner" role="alert">
              <ShieldQuestion size={18} />
              <span>{error}</span>
              <button
                className="icon-button"
                aria-label="Dismiss error"
                onClick={() => setError("")}
              >
                <X size={16} />
              </button>
            </div>
          )}
          {!connected && !loading && (
            <div className="connection-banner">
              <strong>The backend is unavailable.</strong> Start the API on
              127.0.0.1:8000, then{" "}
              <button className="text-button" onClick={() => void refresh()}>
                retry connection
              </button>
              . No example results are shown.
            </div>
          )}
          {page === "dashboard" && (
            <Dashboard
              history={history}
              providers={capabilities?.providers ?? []}
              loading={loading}
              onNew={() => navigate("upload")}
              onHistory={() => navigate("history")}
              onOpen={(id) => void openAnalysis(id)}
            />
          )}
          {page === "upload" && (
            <UploadPage
              capabilities={capabilities}
              preferences={preferences}
              connected={connected}
              onCreated={(a) => {
                setActive(a);
                navigate("result");
                void refresh();
              }}
              onError={setError}
            />
          )}
          {page === "history" && (
            <HistoryPage
              history={history}
              loading={loading}
              onOpen={(id) => void openAnalysis(id)}
              onDelete={(id) => void remove(id)}
              onOffset={(offset) => void refresh(offset)}
              onNew={() => navigate("upload")}
            />
          )}
          {page === "settings" && (
            <SettingsPage
              capabilities={capabilities}
              preferences={preferences}
              onSave={save}
            />
          )}
          {page === "result" && active && (
            <ResultPage
              analysis={active}
              onDelete={() => void remove(active.id)}
              onCancel={() =>
                void api
                  .cancel(active.id)
                  .then(setActive)
                  .catch((e: Error) => setError(e.message))
              }
              onNew={() => navigate("upload")}
            />
          )}
          <footer className="footer">
            <Fingerprint size={14} />
            <span>{disclaimer}</span>
            <span className="footer-end">OPEN SOURCE · LOCAL FIRST</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
