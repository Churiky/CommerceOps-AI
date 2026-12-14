from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

JOB_STATUSES = ("PENDING", "RUNNING", "COMPLETED", "FAILED")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BackgroundJob(Base):
    """Tracks FastAPI BackgroundTasks ingestion/re-indexing jobs in PostgreSQL."""

    __tablename__ = "background_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED')",
            name="ck_background_job_status",
        ),
        CheckConstraint("retry_count >= 0", name="ck_background_job_retry_count_nonnegative"),
        Index(
            "uq_background_jobs_active_document_version",
            "organization_id",
            "resource_id",
            "document_version",
            unique=True,
            postgresql_where=text(
                "document_version IS NOT NULL AND job_type IN ('KNOWLEDGE_INDEX', 'KNOWLEDGE_REINDEX') "
                "AND status IN ('PENDING', 'RUNNING')"
            ),
            sqlite_where=text(
                "document_version IS NOT NULL AND job_type IN ('KNOWLEDGE_INDEX', 'KNOWLEDGE_REINDEX') "
                "AND status IN ('PENDING', 'RUNNING')"
            ),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    job_type: Mapped[str] = mapped_column(String(60), nullable=False)
    resource_id: Mapped[UUID] = mapped_column(index=True, nullable=False)
    document_version: Mapped[int] = mapped_column(Integer, nullable=True)
    storage_provider: Mapped[str] = mapped_column(String(40), nullable=True)
    storage_bucket: Mapped[str] = mapped_column(String(120), nullable=True)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=True)
    source_path: Mapped[str] = mapped_column(String(500), nullable=True)
    source_checksum: Mapped[str] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    error_code: Mapped[str] = mapped_column(String(60), nullable=True)
    retry_of_job_id: Mapped[UUID] = mapped_column(
        ForeignKey("background_jobs.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    # Set once when claimed; chunk writes must confirm this attempt still owns the claim.
    claim_token: Mapped[UUID] = mapped_column(nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )
