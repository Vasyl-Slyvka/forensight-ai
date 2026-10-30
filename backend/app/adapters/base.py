from pathlib import Path
from typing import Protocol

from app.core.config import Settings
from app.schemas import AnalysisOptions, Evidence, MediaAsset


class Analyze(Protocol):
    """Provider-neutral callable; capabilities are published separately as typed metadata."""

    async def __call__(
        self, path: Path, media: MediaAsset, settings: Settings, options: AnalysisOptions
    ) -> list[Evidence]: ...
