from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.ticket import TicketDetailResponse

RecommendationStatusLiteral = Literal["RECOMMENDED", "ALREADY_ASSIGNED", "NO_ELIGIBLE_AGENTS"]


class PriorityWeightsSchema(BaseModel):
    URGENT: int = Field(ge=1, le=100)
    HIGH: int = Field(ge=1, le=100)
    MEDIUM: int = Field(ge=1, le=100)
    LOW: int = Field(ge=1, le=100)


class RoutingConfigUpdateRequest(BaseModel):
    auto_assign_enabled: bool = False
    max_active_workload: int = Field(ge=1, le=500)
    priority_weights: PriorityWeightsSchema
    category_specialist_map: dict[str, list[UUID]] = Field(default_factory=dict)


class RoutingConfigResponse(BaseModel):
    id: UUID | None = None
    organization_id: UUID
    auto_assign_enabled: bool
    max_active_workload: int
    priority_weights: PriorityWeightsSchema
    category_specialist_map: dict[str, list[UUID]]
    updated_by_user_id: UUID | None = None
    updated_at: datetime | None = None


class AgentWorkloadItem(BaseModel):
    user_id: UUID
    full_name: str
    role: str
    assigned_active_tickets: int
    weighted_workload: int
    max_workload: int
    remaining_capacity: int
    workload_percentage: float
    eligible: bool


class WorkloadListResponse(BaseModel):
    scope: Literal["ALL", "OWN"]
    max_active_workload: int
    agents: list[AgentWorkloadItem]


class RoutingCandidateSummary(BaseModel):
    user_id: UUID
    full_name: str
    current_workload: int
    max_workload: int
    routing_score: float
    specialist_match: bool
    eligible: bool
    excluded_reason: str | None = None


class RoutingSuggestionResponse(BaseModel):
    ticket_id: UUID
    recommendation_status: RecommendationStatusLiteral
    recommended_agent_id: UUID | None = None
    recommended_agent_name: str | None = None
    routing_score: float | None = None
    workload_score: float | None = None
    specialist_bonus: float | None = None
    current_workload: int | None = None
    max_workload: int
    ticket_priority_weight: int
    effective_category: str | None = None
    specialist_match: bool = False
    manual_approval_required: bool = True
    reasons: list[str] = Field(default_factory=list)
    candidates: list[RoutingCandidateSummary] = Field(default_factory=list)


class RoutingAssignRequest(BaseModel):
    assigned_user_id: UUID


class RoutingAssignResponse(BaseModel):
    ticket_id: UUID
    previous_assignee_id: UUID | None = None
    new_assignee_id: UUID
    assignment_source: Literal["MANUAL", "AUTO"] = "MANUAL"
    event_id: UUID
    ticket: TicketDetailResponse
