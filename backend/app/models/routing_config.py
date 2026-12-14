from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

DEFAULT_PRIORITY_WEIGHTS: dict[str, int] = {
    "URGENT": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def default_weights_copy() -> dict[str, int]:
    return dict(DEFAULT_PRIORITY_WEIGHTS)


class RoutingConfig(Base):
    """Per-organization smart ticket routing and auto-assign configuration."""

    __tablename__ = "routing_configs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    auto_assign_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    max_active_workload: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    priority_weights: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=default_weights_copy)
    category_specialist_map: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    updated_by_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
