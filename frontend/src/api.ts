import type {
  Analysis,
  AnalysisOptions,
  Capabilities,
  History,
  Report,
} from "./types";

const base = "/api/v1";
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${base}${path}`, init);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body: { detail?: unknown } = await response.json();
      message =
        typeof body.detail === "string"
          ? body.detail
          : JSON.stringify(body.detail ?? message);
    } catch {
      /* A server may return a non-JSON error. */
    }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
export const api = {
  capabilities: () => request<Capabilities>("/capabilities"),
  history: (offset = 0) =>
    request<History>(`/analyses?limit=20&offset=${offset}`),
  analysis: (id: string) =>
    request<Analysis>(`/analyses/${encodeURIComponent(id)}`),
  report: (id: string) =>
    request<Report>(`/analyses/${encodeURIComponent(id)}/report`),
  create: (file: File, options: AnalysisOptions) => {
    const form = new FormData();
    form.append("file", file);
    form.append("options", JSON.stringify(options));
    return request<Analysis>("/analyses", { method: "POST", body: form });
  },
  remove: (id: string) =>
    request<void>(`/analyses/${encodeURIComponent(id)}`, { method: "DELETE" }),
  cancel: (id: string) =>
    request<Analysis>(`/analyses/${encodeURIComponent(id)}/cancel`, {
      method: "POST",
    }),
  reportUrl: (id: string, format: "json" | "html") =>
    `${base}/analyses/${encodeURIComponent(id)}/report?format=${format}`,
};
