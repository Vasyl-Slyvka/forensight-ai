import math
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

DISCLAIMER = "Automated analysis provides supporting evidence, not definitive proof of authenticity or manipulation."
Modality = Literal["image", "audio", "video"]
DetectorId = Literal["diagnostics", "c2pa", "local_ml", "openai", "resemble"]


def default_detectors() -> list[DetectorId]:
    return ["diagnostics", "c2pa"]


def utcnow() -> str:
    return datetime.now(UTC).isoformat()


class AnalysisOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["local", "hybrid", "cloud"] = "local"
    detectors: list[DetectorId] = Field(
        default_factory=default_detectors, min_length=1, max_length=5
    )
    external_consent: bool = False
    watermark_consent: bool = False
    frame_interval_seconds: float = Field(5, ge=1, le=60)
    max_frames: int = Field(12, ge=1, le=60)

    @model_validator(mode="after")
    def check_selection(self) -> "AnalysisOptions":
        if len(self.detectors) != len(set(self.detectors)):
            raise ValueError("Select each detector only once")
        external = set(self.detectors) & {"openai", "resemble"}
        if self.mode == "local" and external:
            raise ValueError("Local mode cannot invoke external providers")
        if self.mode == "cloud" and set(self.detectors) - external:
            raise ValueError("Cloud mode accepts only external detectors")
        if external and not self.external_consent:
            raise ValueError(
                "Explicit external transmission and possible billing consent is required"
            )
        if self.watermark_consent and "resemble" not in external:
            raise ValueError("Watermark billing consent applies only to Resemble")
        return self


class MediaAsset(BaseModel):
    modality: Modality
    mime_type: str
    size_bytes: int = Field(ge=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    metadata: dict[str, Any] = Field(default_factory=dict)


class Evidence(BaseModel):
    evidence_id: str = Field(default_factory=lambda: str(uuid4()))
    provider_id: str
    detector_id: str
    detector_version: str = "1"
    modality: Modality
    signal_type: Literal["provenance", "content", "diagnostic", "cross_modal"]
    status: Literal["completed", "unavailable", "unsupported", "error", "cancelled"]
    finding: Literal[
        "detected", "not_detected", "unavailable", "unsupported", "inconclusive", "error"
    ]
    summary: str
    raw_score: float | None = Field(None, allow_inf_nan=False)
    score_semantics: str | None = None
    calibration_status: str = "uncalibrated"
    timestamp_range: list[float] | None = None
    source_asset_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    derived_asset_hash: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")
    preprocessing_history: list[dict[str, Any]] = Field(default_factory=list)
    issuer: str | None = None
    model_identifier: str | None = None
    evidence_group: str
    error: str | None = None
    execution_time_ms: float = 0
    raw_response_reference: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def check_evidence(self) -> "Evidence":
        if self.timestamp_range is not None:
            if (
                len(self.timestamp_range) != 2
                or any(not math.isfinite(v) or v < 0 for v in self.timestamp_range)
                or self.timestamp_range[1] < self.timestamp_range[0]
            ):
                raise ValueError("Timestamp range must be two finite ordered nonnegative seconds")
        if self.status in {"unavailable", "unsupported", "error"} and self.finding != self.status:
            raise ValueError("Unsuccessful execution must not be normalized to a negative finding")
        if self.status == "completed" and self.finding in {"unavailable", "unsupported", "error"}:
            raise ValueError("Completed execution must have a substantive finding")
        return self


class ProviderCapability(BaseModel):
    provider_id: str
    display_name: str
    version: str = "1"
    supported_modalities: list[str]
    supported_signal_types: list[str]
    requirements: list[str] = Field(default_factory=list)
    capability_status: Literal["available", "unavailable", "manual"]
    external: bool = False
    description: str
    limitations: list[str] = Field(default_factory=list)


class FusionResult(BaseModel):
    ai_origin_evidence: str
    manipulation_evidence: str
    provenance_integrity: str
    cross_modal_consistency: str
    overall_assessment: list[str]
    uncertainty: str
    limitations: list[str]
    groups: list[dict[str, Any]]


class Report(BaseModel):
    schema_version: str = "1.0"
    analysis_id: str
    created_at: str = Field(default_factory=utcnow)
    media: MediaAsset
    evidence: list[Evidence]
    fusion: FusionResult
    preprocessing_history: list[dict[str, Any]] = Field(default_factory=list)
    execution_time_ms: float
    disclaimer: str = DISCLAIMER


class Analysis(BaseModel):
    id: str
    filename: str
    created_at: str
    updated_at: str
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    progress: int
    stage: str
    mode: str
    media: MediaAsset
    options: AnalysisOptions
    error: str | None = None
    report: Report | None = None


class AnalysisHistory(BaseModel):
    items: list[Analysis]
    total: int
    limit: int
    offset: int


class Health(BaseModel):
    status: str
    version: str
    worker: str
    external_enabled: bool


class Capabilities(BaseModel):
    providers: list[ProviderCapability]
    limits: dict[str, float | int]
    settings: dict[str, bool | float | int]
    disclaimer: str
