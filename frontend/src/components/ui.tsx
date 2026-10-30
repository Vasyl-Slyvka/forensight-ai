import { AudioLines, FileImage, FileVideo } from "lucide-react";
import type { Analysis } from "../types";

export const disclaimer =
  "Automated analysis provides supporting evidence, not definitive proof of authenticity or manipulation.";

export const readable = (value: string | undefined | null) =>
  (value ?? "unknown").replaceAll("_", " ");

export const size = (value: number) =>
  value < 1024 * 1024
    ? `${(value / 1024).toFixed(1)} KB`
    : `${(value / 1024 / 1024).toFixed(1)} MB`;

export const date = (value: string) =>
  new Date(value).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

export const ongoing = (a: Analysis) =>
  a.status === "queued" || a.status === "running";

export function MediaIcon({
  modality,
  size: iconSize = 20,
}: {
  modality?: string;
  size?: number;
}) {
  return modality === "audio" ? (
    <AudioLines size={iconSize} />
  ) : modality === "video" ? (
    <FileVideo size={iconSize} />
  ) : (
    <FileImage size={iconSize} />
  );
}

export function Badge({
  children,
  tone = "neutral",
}: {
  children: React.ReactNode;
  tone?: string;
}) {
  return (
    <span className={`badge ${tone}`}>
      <span className="badge-dot" />
      {children}
    </span>
  );
}

export function Status({ status }: { status: string }) {
  return (
    <Badge
      tone={
        status === "completed" || status === "available"
          ? "mint"
          : status === "failed" || status === "error"
            ? "red"
            : status === "running" || status === "queued"
              ? "blue"
              : "neutral"
      }
    >
      {readable(status)}
    </Badge>
  );
}
