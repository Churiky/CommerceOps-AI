from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

SlaStatusLiteral = Literal["ON_TRACK", "AT_RISK", "BREACHED", "COMPLETED", "NOT_APPLICABLE"]


class SlaPriorityTarget(BaseModel):
    first_response_minutes: int = Field(ge=1, le=43200)
    resolution_minutes: int = Field(ge=1, le=129600)


class SlaTargetsMap(BaseModel):
    URGENT: SlaPriorityTarget
    HIGH: SlaPriorityTarget
    MEDIUM: SlaPriorityTarget
    LOW: SlaPriorityTarget


class SlaConfigUpdateRequest(BaseModel):
    enabled: bool
    targets: SlaTargetsMap
    initialize_active_backlog: bool = True


class SlaConfigResponse(BaseModel):
    id: UUID | None = None
    organization_id: UUID
    enabled: bool
    targets: SlaTargetsMap
    active_backlog_without_sla: int = 0
    updated_by_user_id: UUID | None = None
    updated_at: datetime | None = None


class TicketSlaItem(BaseModel):
    ticket_id: UUID
    subject: str
    status: str
    priority: str
    assigned_user_id: UUID | None = None
    assignee_name: str | None = None
    customer_name: str | None = None
    created_at: datetime
    first_response_target_minutes: int | None = None
    resolution_target_minutes: int | None = None
    first_response_due_at: datetime | None = None
    resolution_due_at: datetime | None = None
    first_response_at: datetime | None = None
    resolved_at: datetime | None = None
    first_response_status: SlaStatusLiteral
    resolution_status: SlaStatusLiteral
    overall_status: SlaStatusLiteral
    first_response_remaining_seconds: int | None = None
    resolution_remaining_seconds: int | None = None


class TicketSlaListResponse(BaseModel):
    items: list[TicketSlaItem]
    total: int
    page: int
    page_size: int


class SlaOverviewResponse(BaseModel):
    enabled: bool
    total_tracked_tickets: int
    first_response_completed_count: int
    first_response_compliance_rate: float | None = None
    resolution_completed_count: int
    resolution_compliance_rate: float | None = None
    first_response_at_risk: int
    first_response_breached: int
    resolution_at_risk: int
    resolution_breached: int
    avg_first_response_minutes: float | None = None
    avg_resolution_minutes: float | None = None
