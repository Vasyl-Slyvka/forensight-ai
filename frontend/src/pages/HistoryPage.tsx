import { useState } from "react";
import { ArrowRight, FolderClock, Plus, Search, Trash2 } from "lucide-react";
import type { History } from "../types";
import { size, date, ongoing, MediaIcon, Status } from "../components/ui";

export function HistoryPage({
  history,
  loading,
  onOpen,
  onDelete,
  onOffset,
  onNew,
}: {
  history: History;
  loading: boolean;
  onOpen: (id: string) => void;
  onDelete: (id: string) => void;
  onOffset: (n: number) => void;
  onNew: () => void;
}) {
  const [query, setQuery] = useState("");
  const rows = history.items.filter((a) =>
    `${a.filename} ${a.media?.modality ?? ""} ${a.status}`
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">YOUR CASEBOOK</div>
          <h1>Analysis history</h1>
          <p>
            {history.total} stored{" "}
            {history.total === 1 ? "investigation" : "investigations"} in your
            local workspace.
          </p>
        </div>
        <button className="button primary" onClick={onNew}>
          <Plus size={17} />
          New analysis
        </button>
      </div>
      <section className="panel">
        <div className="table-toolbar">
          <div className="search-field">
            <Search size={17} />
            <input
              aria-label="Filter loaded analyses"
              placeholder="Filter this page by filename, type, or status…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <span className="muted">{rows.length} on this page</span>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>MEDIA FILE</th>
                <th>TYPE</th>
                <th>STATUS</th>
                <th>CREATED</th>
                <th>MODE</th>
                <th>
                  <span className="visually-hidden">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((a) => (
                <tr key={a.id}>
                  <td>
                    <button
                      className="filename-button"
                      onClick={() => onOpen(a.id)}
                    >
                      <span className="media-icon">
                        <MediaIcon modality={a.media?.modality} size={18} />
                      </span>
                      <span>
                        {a.filename}
                        <small>
                          {a.media
                            ? size(a.media.size_bytes)
                            : "Validating media"}
                        </small>
                      </span>
                    </button>
                  </td>
                  <td className="capitalize">{a.media?.modality ?? "—"}</td>
                  <td>
                    <Status status={a.status} />
                  </td>
                  <td>{date(a.created_at)}</td>
                  <td>
                    <span className="mode-label">{a.mode}</span>
                  </td>
                  <td>
                    <div className="table-actions">
                      <button
                        className="icon-button"
                        aria-label={`Open ${a.filename}`}
                        onClick={() => onOpen(a.id)}
                      >
                        <ArrowRight size={17} />
                      </button>
                      <button
                        className="icon-button danger"
                        disabled={ongoing(a)}
                        aria-label={`Delete ${a.filename}`}
                        onClick={() => onDelete(a.id)}
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!rows.length && (
          <div className="empty-state">
            <FolderClock size={30} />
            <h3>
              {loading
                ? "Loading your casebook…"
                : query
                  ? "No matching files on this page."
                  : "No analyses yet."}
            </h3>
            <p>
              {query
                ? "Try another filter or move to another page."
                : "Upload a file to start gathering evidence."}
            </p>
          </div>
        )}
        <div className="pagination">
          <span>
            {history.total ? history.offset + 1 : 0}–
            {Math.min(history.offset + history.limit, history.total)} of{" "}
            {history.total}
          </span>
          <div>
            <button
              className="button small secondary"
              disabled={history.offset === 0}
              onClick={() =>
                onOffset(Math.max(0, history.offset - history.limit))
              }
            >
              Previous
            </button>
            <button
              className="button small secondary"
              disabled={history.offset + history.limit >= history.total}
              onClick={() => onOffset(history.offset + history.limit)}
            >
              Next
            </button>
          </div>
        </div>
      </section>
    </>
  );
}
