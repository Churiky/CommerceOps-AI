from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.customer import CustomerResponse
from app.schemas.order import OrderResponse

TicketStatusLiteral = Literal["OPEN", "IN_PROGRESS", "PENDING", "RESOLVED", "CLOSED"]
TicketPriorityLiteral = Literal["LOW", "MEDIUM", "HIGH", "URGENT"]
SenderTypeLiteral = Literal["CUSTOMER", "AGENT", "SYSTEM"]


class TicketCreateRequest(BaseModel):
    customer_id: UUID
    order_id: UUID | None = None
    assigned_user_id: UUID | None = None
    subject: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=1)
    priority: TicketPriorityLiteral = "MEDIUM"
    source: str = Field(default="manual", max_length=50)

    @field_validator("subject", "description")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class TicketUpdateRequest(BaseModel):
    subject: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, min_length=1)
    priority: TicketPriorityLiteral | None = None
    status: TicketStatusLiteral | None = None


class TicketAssignRequest(BaseModel):
    assigned_user_id: UUID | None = None


class TicketMessageCreateRequest(BaseModel):
    sender_type: SenderTypeLiteral = "AGENT"
    content: str = Field(min_length=1)
    is_internal: bool = False

    @field_validator("content")
    @classmethod
    def strip_content(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Message content cannot be empty.")
        return cleaned


class TicketMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    ticket_id: UUID
    sender_type: str
    sender_user_id: UUID | None
    content: str
    is_internal: bool
    created_at: datetime


class TicketEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    ticket_id: UUID
    actor_user_id: UUID | None
    event_type: str
    previous_value: str | None
    new_value: str | None
    metadata_json: dict[str, Any] | None = None
    created_at: datetime


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    customer_id: UUID
    customer_name: str | None = None
    order_id: UUID | None
    assigned_user_id: UUID | None
    subject: str
    description: str
    category: str | None
    priority: str
    sentiment: str | None
    status: str
    source: str
    created_by_user_id: UUID
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None


class TicketDetailResponse(TicketResponse):
    customer: CustomerResponse | None = None
    order: OrderResponse | None = None
    messages: list[TicketMessageResponse] = []
    events: list[TicketEventResponse] = []


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    total: int
    page: int
    page_size: int
