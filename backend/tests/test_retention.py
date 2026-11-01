import asyncio
import os
import time
from uuid import uuid4

import pytest

from app.core.database import Database, Job
from app.schemas import AnalysisOptions, utcnow
from app.services import worker as worker_module
from app.services.media import inspect_media
from app.services.worker import Worker


def add_job(db, settings, image_bytes, expired=False):
    job_id = str(uuid4())
    directory = settings.assets_dir / job_id
    directory.mkdir(parents=True)
    path = directory / "original"
    path.write_bytes(image_bytes)
    with db.session() as session:
        session.add(
            Job(
                id=job_id,
                filename="private.png",
                created_at=utcnow(),
                updated_at=utcnow(),
                status="cancelled" if expired else "queued",
                progress=0,
                stage="Queued",
                mode="local",
                media=inspect_media(path, settings).model_dump(),
                options=AnalysisOptions(detectors=["diagnostics"]).model_dump(),
                expires_at=time.time() + (-1 if expired else 3600),
            )
        )
    return job_id


@pytest.mark.parametrize("orphan", [False, True])
def test_retention_failure_allows_progress_and_eventual_restart_cleanup(
    settings, image_bytes, monkeypatch, caplog, orphan
):
    db = Database(settings)
    failed = add_job(db, settings, image_bytes, expired=True)
    other = add_job(db, settings, image_bytes, expired=True)
    queued = add_job(db, settings, image_bytes)
    failed_path = settings.assets_dir / failed
    if orphan:
        with db.session() as session:
            session.delete(session.get(Job, failed))
        os.utime(failed_path, (time.time() - 7200, time.time() - 7200))
    remove = worker_module.remove_asset_directory
    attempts = []

    def locked(root, path):
        if path == failed_path:
            attempts.append(path)
            raise PermissionError("private-path-and-filename")
        remove(root, path)

    monkeypatch.setattr(worker_module, "remove_asset_directory", locked)
    worker = Worker(db, settings)

    async def run():
        task = asyncio.create_task(worker.run())
        try:
            for _ in range(30):
                if db.get(queued).status == "completed":
                    break
                await asyncio.sleep(0.02)
            assert db.get(queued).status == "completed"
            await asyncio.sleep(0.25)
            assert len(attempts) == 1  # Idle polls do not retry cleanup.
            assert worker.cleanup_at > time.monotonic()
            assert db.get(other) is None
            assert failed_path.exists()
            assert orphan or db.get(failed) is not None
            worker.cleanup_at = 0  # Simulate the next scheduled sweep.
            for _ in range(30):
                if len(attempts) == 2:
                    break
                await asyncio.sleep(0.02)
            assert len(attempts) == 2
        finally:
            worker.stop.set()
            await task

    try:
        asyncio.run(run())
        assert "retention_cleanup_failed" in caplog.text
        assert "private-path-and-filename" not in caplog.text
        monkeypatch.setattr(worker_module, "remove_asset_directory", remove)
        db.engine.dispose()
        restarted = Database(settings)
        try:
            restarted.recover()
            Worker(restarted, settings).cleanup()
            assert not failed_path.exists()
            assert restarted.get(failed) is None
            assert restarted.get(queued).status == "completed"
        finally:
            restarted.engine.dispose()
    finally:
        db.engine.dispose()


def test_sweep_level_failure_is_throttled_without_blocking_claim(
    settings, image_bytes, monkeypatch
):
    db = Database(settings)
    queued = add_job(db, settings, image_bytes)
    worker = Worker(db, settings)
    attempts = []

    def failed_sweep():
        attempts.append(True)
        raise OSError("storage unavailable")

    monkeypatch.setattr(worker, "cleanup", failed_sweep)

    async def run():
        task = asyncio.create_task(worker.run())
        try:
            for _ in range(50):
                if db.get(queued).status == "completed":
                    break
                await asyncio.sleep(0.02)
            assert db.get(queued).status == "completed"
            await asyncio.sleep(0.3)
            assert len(attempts) == 1
            assert worker.cleanup_at > time.monotonic()
        finally:
            worker.stop.set()
            await task

    try:
        asyncio.run(run())
    finally:
        db.engine.dispose()
