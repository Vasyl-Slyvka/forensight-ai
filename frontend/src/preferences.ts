import type { Preferences } from "./types";

export const defaults: Preferences = {
  mode: "local",
  detectors: ["diagnostics", "c2pa"],
  frame_interval_seconds: 5,
  max_frames: 12,
};

export function frameLimit(serverMax = 60): number {
  return Number.isFinite(serverMax)
    ? Math.max(1, Math.min(60, Math.floor(serverMax)))
    : 60;
}

export function samplingError(
  frames: number,
  interval: number,
  serverMax = 60,
): string {
  if (!Number.isInteger(frames) || frames < 1 || frames > frameLimit(serverMax))
    return `Maximum sampled frames must be a whole number from 1 to ${frameLimit(serverMax)}.`;
  if (!Number.isFinite(interval) || interval < 1 || interval > 60)
    return "Video sampling interval must be a number from 1 to 60 seconds.";
  return "";
}

export function normalizePreferences(
  stored: unknown,
  serverMax = 60,
): Preferences {
  const value =
    stored && typeof stored === "object" && !Array.isArray(stored)
      ? (stored as Record<string, unknown>)
      : {};
  const supported = ["diagnostics", "c2pa", "local_ml", "openai", "resemble"];
  const bounded = (candidate: unknown, fallback: number, maximum: number) =>
    typeof candidate === "number" && Number.isFinite(candidate)
      ? Math.max(1, Math.min(maximum, candidate))
      : Math.min(fallback, maximum);
  return {
    mode:
      value.mode === "local" ||
      value.mode === "hybrid" ||
      value.mode === "cloud"
        ? value.mode
        : defaults.mode,
    detectors: Array.isArray(value.detectors)
      ? [
          ...new Set(
            value.detectors.filter(
              (id): id is string =>
                typeof id === "string" && supported.includes(id),
            ),
          ),
        ]
      : defaults.detectors,
    frame_interval_seconds: bounded(value.frame_interval_seconds, 5, 60),
    max_frames: Math.round(
      bounded(value.max_frames, 12, frameLimit(serverMax)),
    ),
  };
}
