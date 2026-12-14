from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

DEFAULT_SLA_TARGETS: dict[str, dict[str, int]] = {
    "URGENT": {"first_response_minutes": 15, "resolution_minutes": 240},
    "HIGH": {"first_response_minutes": 60, "resolution_minutes": 720},
    "MEDIUM": {"first_response_minutes": 240, "resolution_minutes": 1440},
    "LOW": {"first_response_minutes": 480, "resolution_minutes": 2880},
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def default_targets_copy() -> dict[str, dict[str, int]]:
    return {k: dict(v) for k, v in DEFAULT_SLA_TARGETS.items()}


class SlaConfig(Base):
    """Per-organization SLA configuration (24/7 elapsed time in v1)."""

    __tablename__ = "sla_configs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    targets_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=default_targets_copy)
    updated_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
