import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select

from app.adapters.base import Analyze
from app.adapters.local import analyze_c2pa, analyze_diagnostics
from app.core.config import Settings
from app.core.database import Database, Job
from app.fusion import fuse
from app.schemas import Evidence, Report
from app.services.media import hash_file, preprocess_video
from app.services.storage import remove_asset_directory

logger = logging.getLogger("forensight.worker")


class WorkerLease:
    """An OS lease prevents a second worker from recovering an active process's jobs."""

    def __init__(self, path: Path):
        self.stream = path.open("a+b")
        self.stream.seek(0)
        self.stream.write(b"0")
        self.stream.flush()
        self.stream.seek(0)
        try:
            if sys.platform == "win32":
                import msvcrt

                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl  # type: ignore[import-not-found]

                fcntl.flock(self.stream, fcntl.LOCK_EX | fcntl.LOCK_NB)  # type: ignore[attr-defined]
        except OSError as exc:
            self.stream.close()
            raise RuntimeError(
                "A ForenSight worker already owns this data directory. Use one Uvicorn worker."
            ) from exc

    def close(self) -> None:
        self.stream.close()


class Worker:
    def __init__(self, database: Database, settings: Settings):
        self.database = database
        self.settings = settings
        self.stop = asyncio.Event()
        self.active_id: str | None = None
        self.cleanup_at = 0.0

    def asset_path(self, job_id: str) -> Path:
        return self.settings.assets_dir / job_id / "original"

    def cleanup(self) -> None:
        now = time.time()
        with self.database.session() as session:
            ids = list(
                session.scalars(
                    select(Job.id).where(
                        Job.expires_at < now, Job.status.not_in(["queued", "running"])
                    )
                )
            )
            for job_id in ids:
                path = self.settings.assets_dir / job_id
                try:
                    remove_asset_directory(self.settings.assets_dir, path)
                except (OSError, ValueError) as exc:
                    self.log_cleanup_failure(exc)
                    continue
                # Retain failed targets so a later sweep/restart can retry them.
                session.execute(delete(Job).where(Job.id == job_id))
        # Failed/crashed uploads never became jobs. Keep recent directories to avoid
        # racing an upload; native processing has hard deadlines shorter than this.
        with self.database.session() as session:
            known = set(session.scalars(select(Job.id)))
        for path in self.settings.assets_dir.iterdir():
            try:
                if path.is_dir() and path.name not in known and path.stat().st_mtime < now - 3600:
                    remove_asset_directory(self.settings.assets_dir, path)
            except (OSError, ValueError) as exc:
                self.log_cleanup_failure(exc)

    @staticmethod
    def log_cleanup_failure(exc: Exception) -> None:
        # Exception strings can contain private paths. Each target is attempted
        # only once per scheduled sweep, including unsuccessful sweeps.
        logger.warning(
            json.dumps({"event": "retention_cleanup_failed", "error_type": type(exc).__name__})
        )

    async def run(self) -> None:
        while not self.stop.is_set():
            try:
                if time.monotonic() >= self.cleanup_at:
                    try:
                        await asyncio.to_thread(self.cleanup)
                    except Exception as exc:
                        self.log_cleanup_failure(exc)
                    finally:
                        self.cleanup_at = time.monotonic() + 60
                job_id = await asyncio.to_thread(self.database.claim)
                if job_id:
                    self.active_id = job_id
                    await self.process(job_id)
                    self.active_id = None
                    continue
            except Exception as exc:
                logger.error(
                    json.dumps({"event": "worker_failure", "error_type": type(exc).__name__})
                )
            try:
                await asyncio.wait_for(self.stop.wait(), timeout=0.2)
            except TimeoutError:
                pass

    async def process(self, job_id: str) -> None:
        from app.adapters.local_ml import analyze_local_ml
        from app.adapters.providers import analyze_openai, analyze_resemble

        start = time.perf_counter()
        job = self.database.get(job_id)
        if not job:
            return
        path = self.asset_path(job_id)
        history: list[dict[str, Any]] = []
        try:
            if (
                path.stat().st_size != job.media.size_bytes
                or await asyncio.to_thread(hash_file, path) != job.media.sha256
            ):
                self.database.update_running(
                    job_id,
                    status="failed",
                    stage="Integrity check failed",
                    error="Stored original no longer matches the uploaded SHA-256; no detectors were invoked.",
                )
                return
            if job.media.modality == "video":
                self.database.update_running(
                    job_id, stage="Sampling representative frames", progress=15
                )
                history = await asyncio.to_thread(
                    preprocess_video, path, job.media, job.options, self.settings
                )
            current = self.database.get(job_id)
            if current is None or current.status != "running":
                return
            functions: dict[str, Analyze] = {
                "diagnostics": analyze_diagnostics,
                "c2pa": analyze_c2pa,
                "local_ml": analyze_local_ml,
                "openai": analyze_openai,
                "resemble": analyze_resemble,
            }

            async def isolated(detector: str) -> list[Evidence]:
                began = time.perf_counter()
                try:
                    external_count = len(set(job.options.detectors) & {"openai", "resemble"})
                    if (
                        detector in {"openai", "resemble"}
                        and external_count > self.settings.max_external_invocations
                    ):
                        return [
                            Evidence(
                                provider_id=detector,
                                detector_id=detector,
                                modality=job.media.modality,
                                signal_type="provenance" if detector == "openai" else "content",
                                status="unavailable",
                                finding="unavailable",
                                summary="Current server invocation budget blocks this queued selection; no file was transmitted.",
                                source_asset_hash=job.media.sha256,
                                evidence_group=f"{detector}:{job.media.sha256}",
                            )
                        ]
                    timeout = (
                        self.settings.provider_timeout_seconds
                        if detector in {"openai", "resemble"}
                        else 180
                    )
                    results = await asyncio.wait_for(
                        functions[detector](path, job.media, self.settings, job.options),
                        timeout=timeout,
                    )
                    for item in results:
                        item.execution_time_ms = (time.perf_counter() - began) * 1000
                    return results
                except Exception as exc:
                    return [
                        Evidence(
                            provider_id=detector,
                            detector_id=detector,
                            modality=job.media.modality,
                            signal_type="provenance"
                            if detector in {"c2pa", "openai"}
                            else "content",
                            status="error",
                            finding="error",
                            summary="Detector failed; other evidence remains available.",
                            source_asset_hash=job.media.sha256,
                            evidence_group=f"{detector}:{job.media.sha256}",
                            error=f"{type(exc).__name__}: detector failed or timed out; no negative finding inferred.",
                            execution_time_ms=(time.perf_counter() - began) * 1000,
                        )
                    ]

            self.database.update_running(job_id, stage="Running selected detectors", progress=40)
            # Jobs are serialized. Adapters run concurrently within the one job;
            # each selected cloud provider gets at most one POST invocation.
            results = await asyncio.gather(*(isolated(name) for name in job.options.detectors))
            evidence = [item for items in results for item in items]
            self.database.update_running(job_id, stage="Fusing evidence", progress=90)
            report = Report(
                analysis_id=job_id,
                media=job.media,
                evidence=evidence,
                fusion=fuse(evidence),
                preprocessing_history=history,
                execution_time_ms=(time.perf_counter() - start) * 1000,
            )
            self.database.update_running(
                job_id,
                status="completed",
                stage="Complete",
                progress=100,
                report=report.model_dump(mode="json"),
            )
            logger.info(
                json.dumps(
                    {
                        "event": "analysis_completed",
                        "analysis_id": job_id,
                        "execution_time_ms": round(report.execution_time_ms),
                    }
                )
            )
        except Exception as exc:
            self.database.update_running(
                job_id,
                status="failed",
                stage="Failed",
                error=f"{type(exc).__name__}: local processing failed. No authenticity conclusion is available.",
            )
