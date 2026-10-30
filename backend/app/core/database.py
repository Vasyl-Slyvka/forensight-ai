from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import (
    JSON,
    Float,
    Integer,
    String,
    create_engine,
    event,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.core.config import Settings
from app.schemas import Analysis, utcnow


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "analyses"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    filename: Mapped[str] = mapped_column(String)
    created_at: Mapped[str] = mapped_column(String, index=True)
    updated_at: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, index=True, default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    stage: Mapped[str] = mapped_column(String, default="Queued")
    mode: Mapped[str] = mapped_column(String)
    media: Mapped[dict[str, Any]] = mapped_column(JSON)
    options: Mapped[dict[str, Any]] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(String, nullable=True)
    report: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    expires_at: Mapped[float] = mapped_column(Float, index=True)


class Database:
    def __init__(self, settings: Settings):
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(
            f"sqlite:///{(settings.data_dir.resolve() / 'forensight.db').as_posix()}",
            connect_args={"check_same_thread": False, "timeout": 30},
        )

        @event.listens_for(self.engine, "connect")
        def configure_sqlite(connection: Any, _: Any) -> None:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA busy_timeout=30000")

        Base.metadata.create_all(self.engine)
        self.factory = sessionmaker(self.engine, expire_on_commit=False)

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self.factory() as session:
            with session.begin():
                yield session

    def recover(self) -> int:
        # Do not replay uncertain billable requests after a process interruption.
        with self.session() as session:
            ids = list(session.scalars(select(Job.id).where(Job.status == "running")))
            if ids:
                session.execute(
                    update(Job)
                    .where(Job.id.in_(ids))
                    .values(
                        status="failed",
                        stage="Interrupted",
                        updated_at=utcnow(),
                        error="Worker interrupted. Create a new analysis to retry; external calls were not replayed.",
                    )
                )
            return len(ids)

    def claim(self) -> str | None:
        # BEGIN IMMEDIATE serializes selection+claim, including across processes.
        with self.engine.connect() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            row = connection.execute(
                select(Job.id).where(Job.status == "queued").order_by(Job.created_at).limit(1)
            ).first()
            if row is None:
                connection.commit()
                return None
            job_id = str(row[0])
            connection.execute(
                update(Job)
                .where(Job.id == job_id, Job.status == "queued")
                .values(
                    status="running",
                    progress=5,
                    stage="Inspecting original media",
                    updated_at=utcnow(),
                )
            )
            connection.commit()
            return job_id

    def enqueue(self, job: Job, maximum: int) -> bool:
        with self.engine.connect() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            count = (
                connection.scalar(
                    select(func.count())
                    .select_from(Job)
                    .where(Job.status.in_(["queued", "running"]))
                )
                or 0
            )
            if count >= maximum:
                connection.rollback()
                return False
            connection.execute(
                insert(Job).values(
                    {column.name: getattr(job, column.name) for column in Job.__table__.columns}
                )
            )
            connection.commit()
            return True

    def get(self, job_id: str) -> Analysis | None:
        with self.session() as session:
            job = session.get(Job, job_id)
            return self.serialize(job) if job else None

    @staticmethod
    def serialize(job: Job, include_report: bool = True) -> Analysis:
        return Analysis.model_validate(
            {name: getattr(job, name) for name in Analysis.model_fields if name != "report"}
            | {"report": job.report if include_report else None}
        )

    def update_running(self, job_id: str, **values: Any) -> None:
        with self.session() as session:
            session.execute(
                update(Job)
                .where(Job.id == job_id, Job.status == "running")
                .values(**values, updated_at=utcnow())
            )
