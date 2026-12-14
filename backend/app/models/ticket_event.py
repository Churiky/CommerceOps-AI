from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

TICKET_EVENT_TYPES = (
    "TICKET_CREATED",
    "STATUS_CHANGED",
    "PRIORITY_CHANGED",
    "ASSIGNED",
    "MESSAGE_ADDED",
    "INTERNAL_NOTE_ADDED",
    "TICKET_RESOLVED",
    "TICKET_CLOSED",
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TicketEvent(Base):
    """Immutable audit timeline event for a ticket."""

    __tablename__ = "ticket_events"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    ticket_id: Mapped[UUID] = mapped_column(
        ForeignKey("tickets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    actor_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    previous_value: Mapped[str] = mapped_column(String(255), nullable=True)
    new_value: Mapped[str] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    ticket = relationship("Ticket", back_populates="events")
