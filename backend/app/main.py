import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.orm import defer
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.adapters.local import local_capabilities
from app.core.config import Settings
from app.core.database import Database, Job
from app.reporting.html import render_html
from app.schemas import (
    DISCLAIMER,
    Analysis,
    AnalysisHistory,
    AnalysisOptions,
    Capabilities,
    Evidence,
    Health,
    ProviderCapability,
    Report,
    utcnow,
)
from app.services.media import MediaError, inspect_media
from app.services.storage import remove_asset_directory
from app.services.worker import Worker, WorkerLease

logger = logging.getLogger("forensight")


class RequestGuard:
    def __init__(self, app: ASGIApp, maximum: int):
        self.app = app
        self.maximum = maximum
        self.active_uploads = 0

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        if scope["method"] in {"POST", "PUT", "PATCH", "DELETE"}:
            origin = headers.get(b"origin", b"").decode("latin-1")
            allowed = {
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:8000",
                "http://127.0.0.1:8000",
                "http://localhost:8080",
                "http://127.0.0.1:8080",
            }
            if origin and origin not in allowed:
                await JSONResponse({"detail": "Untrusted browser origin"}, status_code=403)(
                    scope, receive, send
                )
                return
        try:
            if int(headers.get(b"content-length", b"0")) > self.maximum:
                await JSONResponse({"detail": "Request exceeds upload limit"}, status_code=413)(
                    scope, receive, send
                )
                return
        except ValueError:
            await JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)(
                scope, receive, send
            )
            return
        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.maximum:
                raise HTTPException(413, "Request exceeds upload limit")
            return message

        async def guarded_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                policy = b"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"
                if scope["path"] in {"/docs", "/docs/oauth2-redirect", "/redoc"}:
                    policy = (
                        b"default-src 'self'; script-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
                        b"style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
                        b"img-src 'self' data: https://fastapi.tiangolo.com; "
                        b"font-src 'self' https://fonts.gstatic.com; frame-ancestors 'none'"
                    )
                message.setdefault("headers", []).extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"cache-control", b"no-store"),
                        (
                            b"content-security-policy",
                            policy,
                        ),
                    ]
                )
            await send(message)

        upload = scope["method"] == "POST" and scope["path"] == "/api/v1/analyses"
        if upload and self.active_uploads >= 2:
            await JSONResponse(
                {"detail": "Two uploads are already being validated; retry later"}, status_code=429
            )(scope, receive, send)
            return
        if upload:
            self.active_uploads += 1
        try:
            await self.app(scope, limited_receive, guarded_send)
        finally:
            if upload:
                self.active_uploads -= 1


def create_app(settings: Settings | None = None, start_worker: bool = True) -> FastAPI:
    config = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        config.assets_dir.mkdir(parents=True, exist_ok=True)
        database = Database(config)
        lease = WorkerLease(config.data_dir / "worker.lock") if start_worker else None
        worker = Worker(database, config)
        application.state.database = database
        application.state.worker = worker
        if start_worker:
            recovered = database.recover()
            logger.info(json.dumps({"event": "worker_started", "interrupted_jobs": recovered}))
        task = asyncio.create_task(worker.run()) if start_worker else None
        try:
            yield
        finally:
            worker.stop.set()
            if task:
                # Let bounded native/provider operations finish; uncertain external
                # requests are never automatically repeated on the next startup.
                await task
            if lease:
                lease.close()
            database.engine.dispose()

    application = FastAPI(
        title="ForenSight",
        version="0.1.1",
        lifespan=lifespan,
        description="Single-user local evidence analysis. " + DISCLAIMER,
    )
    application.add_middleware(RequestGuard, maximum=(config.max_upload_mb + 1) * 1024 * 1024)
    application.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver", "api"],
    )

    def database() -> Database:
        return application.state.database  # type: ignore[no-any-return]

    def get_job(job_id: str) -> Analysis:
        try:
            parsed = str(UUID(job_id))
        except ValueError as exc:
            raise HTTPException(404, "Analysis not found") from exc
        job = database().get(parsed)
        if not job:
            raise HTTPException(404, "Analysis not found")
        return job

    def capabilities():
        from app.adapters.local_ml import local_ml_capability
        from app.adapters.providers import provider_capabilities

        return (
            local_capabilities(config)
            + [local_ml_capability(config)]
            + provider_capabilities(config)
        )

    @application.get("/api/v1/health", response_model=Health)
    def health():
        return {
            "status": "ok",
            "version": "0.1.1",
            "worker": "running" if start_worker else "disabled",
            "external_enabled": config.enable_external,
        }

    @application.get("/api/v1/providers", response_model=list[ProviderCapability])
    def providers():
        return capabilities()

    @application.get("/api/v1/capabilities", response_model=Capabilities)
    def get_capabilities():
        return {
            "providers": capabilities(),
            "limits": {
                "max_upload_mb": config.max_upload_mb,
                "max_duration_seconds": config.max_duration_seconds,
                "max_pixels": config.max_pixels,
            },
            "settings": {
                "retention_hours": config.retention_hours,
                "frame_interval_seconds": config.frame_interval_seconds,
                "max_frames": config.max_frames,
                "external_enabled": config.enable_external,
                "watermark_enabled": config.enable_resemble_watermark,
                "max_external_invocations": config.max_external_invocations,
            },
            "disclaimer": DISCLAIMER,
        }

    @application.post("/api/v1/analyses", status_code=202, response_model=Analysis)
    async def create_analysis(
        file: Annotated[UploadFile, File()], options: Annotated[str, Form()] = "{}"
    ):
        try:
            selected = AnalysisOptions.model_validate_json(options)
            if "frame_interval_seconds" not in selected.model_fields_set:
                selected.frame_interval_seconds = config.frame_interval_seconds
            if "max_frames" not in selected.model_fields_set:
                selected.max_frames = config.max_frames
            if selected.max_frames > config.max_frames:
                raise HTTPException(422, "Requested frame count exceeds the server sampling limit")
        except ValidationError as exc:
            await file.close()
            raise HTTPException(
                422, "Invalid analysis options: " + "; ".join(e["msg"] for e in exc.errors())
            ) from exc
        external = set(selected.detectors) & {"openai", "resemble"}
        if external and not config.enable_external:
            raise HTTPException(403, "External providers are disabled by server configuration")
        if len(external) > config.max_external_invocations:
            raise HTTPException(422, "Selected providers exceed the per-analysis invocation budget")
        if selected.watermark_consent and not config.enable_resemble_watermark:
            raise HTTPException(
                403, "Billable watermark analysis is disabled by server configuration"
            )
        with database().session() as session:
            pending = (
                session.scalar(
                    select(func.count())
                    .select_from(Job)
                    .where(Job.status.in_(["queued", "running"]))
                )
                or 0
            )
        if pending >= config.max_pending_jobs:
            raise HTTPException(429, "Analysis queue is full")
        job_id = str(uuid4())
        directory = config.assets_dir / job_id
        directory.mkdir()
        path = directory / "original"
        try:
            count = 0
            with path.open("xb") as stream:
                while chunk := await file.read(1024 * 1024):
                    count += len(chunk)
                    if count > config.max_upload_mb * 1024 * 1024:
                        raise HTTPException(413, "File exceeds upload limit")
                    stream.write(chunk)
            media = await asyncio.to_thread(inspect_media, path, config)
            timestamp = utcnow()
            filename = Path((file.filename or "upload").replace("\\", "/")).name
            filename = "".join(c for c in filename if c.isprintable())[:240] or "upload"
            queued = database().enqueue(
                Job(
                    id=job_id,
                    filename=filename,
                    created_at=timestamp,
                    updated_at=timestamp,
                    status="queued",
                    progress=0,
                    stage="Queued",
                    mode=selected.mode,
                    media=media.model_dump(mode="json"),
                    options=selected.model_dump(mode="json"),
                    expires_at=time.time() + config.retention_hours * 3600,
                ),
                config.max_pending_jobs,
            )
            if not queued:
                raise HTTPException(429, "Analysis queue is full")
        except MediaError as exc:
            remove_asset_directory(config.assets_dir, directory)
            raise HTTPException(415, str(exc)) from exc
        except BaseException:
            remove_asset_directory(config.assets_dir, directory)
            raise
        finally:
            await file.close()
        return database().get(job_id)

    @application.get("/api/v1/analyses", response_model=AnalysisHistory)
    def history(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
        with database().session() as session:
            jobs = session.scalars(
                select(Job)
                .options(defer(Job.report))
                .order_by(Job.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
            items = [database().serialize(job, include_report=False) for job in jobs]
            total = session.scalar(select(func.count()).select_from(Job))
            return {"items": items, "total": total, "limit": limit, "offset": offset}

    @application.get("/api/v1/analyses/{job_id}", response_model=Analysis)
    def analysis(job_id: str):
        return get_job(job_id)

    @application.get("/api/v1/analyses/{job_id}/evidence", response_model=list[Evidence])
    def evidence(job_id: str):
        job = get_job(job_id)
        if not job.report:
            raise HTTPException(409, "Report is not available")
        return job.report.evidence

    @application.get(
        "/api/v1/analyses/{job_id}/report",
        response_model=Report,
        responses={200: {"content": {"text/html": {"schema": {"type": "string"}}}}},
    )
    def report(job_id: str, format: str = Query("json", pattern="^(json|html)$")):
        job = get_job(job_id)
        if not job.report:
            raise HTTPException(409, "Report is not available")
        if format == "html":
            return HTMLResponse(render_html(job.report, job.filename))
        return JSONResponse(
            Report.model_validate(job.report).model_dump(mode="json"),
            headers={"Content-Disposition": f'attachment; filename="forensight-{job.id}.json"'},
        )

    @application.post("/api/v1/analyses/{job_id}/cancel", response_model=Analysis)
    def cancel(job_id: str):
        job = get_job(job_id)
        with database().session() as session:
            # A conditional UPDATE cannot overwrite a job claimed concurrently.
            session.execute(
                update(Job)
                .where(Job.id == job.id, Job.status == "queued")
                .values(
                    status="cancelled",
                    stage="Cancelled before execution",
                    updated_at=utcnow(),
                )
            )
            row = session.get(Job, job.id)
            if row and row.status == "running":
                raise HTTPException(
                    409,
                    "Running analysis cannot be cancelled safely; a provider request may already be billable",
                )
        return database().get(job.id)

    @application.delete("/api/v1/analyses/{job_id}", status_code=204)
    def remove(job_id: str):
        job = get_job(job_id)
        with database().session() as session:
            row = session.get(Job, job.id)
            if row and row.status in {"queued", "running"}:
                raise HTTPException(
                    409, "Cancel a queued job or wait for the running analysis before deletion"
                )
            if row:
                directory = config.assets_dir / job.id
                remove_asset_directory(config.assets_dir, directory)
                session.delete(row)

    return application


app = create_app()
