export type Mode = "local" | "hybrid" | "cloud";
export interface Provider {
  provider_id: string;
  display_name: string;
  version: string;
  supported_modalities: string[];
  supported_signal_types: string[];
  requirements: string[];
  capability_status: string;
  external: boolean;
  description: string;
  limitations: string[];
}
export interface Capabilities {
  providers: Provider[];
  limits: {
    max_upload_mb: number;
    max_duration_seconds: number;
    max_pixels: number;
  };
  settings: {
    external_enabled: boolean;
    watermark_enabled: boolean;
    max_external_invocations: number;
    retention_hours: number;
    frame_interval_seconds: number;
    max_frames: number;
  };
  disclaimer: string;
}
export interface Media {
  modality: string;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  metadata: Record<string, unknown>;
}
export interface Evidence {
  evidence_id: string;
  provider_id: string;
  detector_id: string;
  detector_version: string;
  modality: string;
  signal_type: string;
  status: string;
  finding: string;
  summary: string;
  raw_score: number | null;
  score_semantics: string | null;
  calibration_status: string;
  timestamp_range: unknown;
  source_asset_hash: string;
  derived_asset_hash: string | null;
  preprocessing_history: unknown[];
  issuer: string | null;
  model_identifier: string | null;
  evidence_group: string;
  error: string | null;
  execution_time_ms: number;
  raw_response_reference: string | null;
  details: Record<string, unknown>;
}
export interface Fusion {
  ai_origin_evidence: string;
  manipulation_evidence: string;
  provenance_integrity: string;
  cross_modal_consistency: string;
  overall_assessment: string[];
  uncertainty: string;
  limitations: string[];
  groups: Record<string, unknown>[];
}
export interface Report {
  schema_version: string;
  analysis_id: string;
  created_at: string;
  media: Media;
  evidence: Evidence[];
  fusion: Fusion;
  preprocessing_history: unknown[];
  execution_time_ms: number;
  disclaimer: string;
}
export interface AnalysisOptions {
  mode: Mode;
  detectors: string[];
  external_consent: boolean;
  watermark_consent: boolean;
  frame_interval_seconds: number;
  max_frames: number;
}
export interface Analysis {
  id: string;
  filename: string;
  created_at: string;
  updated_at: string;
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  progress: number;
  stage: string;
  mode: Mode;
  media: Media | null;
  options: AnalysisOptions;
  error: string | null;
  report: Report | null;
}
export interface History {
  items: Analysis[];
  total: number;
  limit: number;
  offset: number;
}
export interface Preferences {
  mode: Mode;
  detectors: string[];
  frame_interval_seconds: number;
  max_frames: number;
}
