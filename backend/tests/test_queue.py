import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from app.core.database import Database, Job
from app.schemas import AnalysisOptions, MediaAsset, utcnow
from app.services.worker import WorkerLease


def test_atomic_claims_never_execute_a_job_twice(settings):
    db = Database(settings)
    ids = [str(uuid4()) for _ in range(8)]
    with db.session() as session:
        for job_id in ids:
            session.add(
                Job(
                    id=job_id,
                    filename="sample.png",
                    created_at=utcnow(),
                    updated_at=utcnow(),
                    status="queued",
                    progress=0,
                    stage="Queued",
                    mode="local",
                    media=MediaAsset(
                        modality="image", mime_type="image/png", size_bytes=10, sha256="a" * 64
                    ).model_dump(),
                    options=AnalysisOptions().model_dump(),
                    expires_at=time.time() + 3600,
                )
            )
    with ThreadPoolExecutor(max_workers=4) as pool:
        claimed = list(pool.map(lambda _: db.claim(), range(12)))
    assert len({job_id for job_id in claimed if job_id}) == 8
    assert sorted(job_id for job_id in claimed if job_id) == sorted(ids)
    assert db.claim() is None
    assert db.recover() == 8
    assert all(db.get(job_id).status == "failed" for job_id in ids)
    db.engine.dispose()


def test_exclusive_worker_lease(tmp_path):
    first = WorkerLease(tmp_path / "worker.lock")
    try:
        with pytest.raises(RuntimeError, match="already owns"):
            WorkerLease(tmp_path / "worker.lock")
    finally:
        first.close()
    second = WorkerLease(tmp_path / "worker.lock")
    second.close()
