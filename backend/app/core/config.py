from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FORENSIGHT_", env_file=".env", extra="ignore")

    data_dir: Path = Path("data")
    max_upload_mb: int = Field(50, ge=1, le=150)
    max_duration_seconds: float = Field(300, gt=0, le=3600)
    max_pixels: int = Field(24_000_000, ge=1, le=100_000_000)
    retention_hours: float = Field(24, gt=0, le=8760)
    frame_interval_seconds: float = Field(5, ge=1, le=60)
    max_frames: int = Field(12, ge=1, le=60)
    enable_external: bool = False
    openai_api_key: str = Field("", repr=False)
    resemble_api_key: str = Field("", repr=False)
    enable_resemble_watermark: bool = False
    max_external_invocations: int = Field(2, ge=0, le=2)
    provider_timeout_seconds: float = Field(60, ge=1, le=600)
    subprocess_timeout_seconds: float = Field(30, ge=1, le=120)
    local_model_path: str = ""
    local_model_revision: str = ""
    c2pa_trust_anchors_path: str = ""
    ffmpeg_path: str = ""
    ffprobe_path: str = ""
    max_pending_jobs: int = Field(20, ge=1, le=100)

    @property
    def assets_dir(self) -> Path:
        return self.data_dir.resolve() / "assets"
