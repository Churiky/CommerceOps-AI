from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class DateRangeMeta(BaseModel):
    preset: str
    start_date: datetime
    end_date: datetime
    timezone: str = "UTC"


class AnalyticsOverviewResponse(BaseModel):
    date_range: DateRangeMeta
    total_tickets: int
    open_tickets: int
    pending_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    reopened_tickets: int
    unassigned_tickets: int
    current_backlog_tickets: int
    first_response_count: int
    first_response_rate: float
    avg_first_response_minutes: float | None
    resolved_with_timestamp_count: int
    resolution_rate: float
    avg_resolution_minutes: float | None
    median_resolution_minutes: float | None


class TicketTrendPoint(BaseModel):
    bucket: str
    created_count: int
    resolved_count: int


class TicketTrendsResponse(BaseModel):
    date_range: DateRangeMeta
    group_by: Literal["day", "week"]
    series: list[TicketTrendPoint]


class DistributionBucket(BaseModel):
    label: str
    count: int
    percentage: float


class TicketDistributionResponse(BaseModel):
    date_range: DateRangeMeta
    total_tickets: int
    by_status: list[DistributionBucket]
    by_priority: list[DistributionBucket]
    by_category: list[DistributionBucket]
    by_sentiment: list[DistributionBucket]


class AgentPerformanceItem(BaseModel):
    user_id: UUID
    full_name: str
    role: str
    assigned_tickets: int
    resolved_assigned_tickets: int
    avg_resolution_minutes_assigned: float | None
    first_responded_tickets: int
    avg_first_response_minutes: float | None
    active_assigned_tickets: int


class AgentPerformanceResponse(BaseModel):
    date_range: DateRangeMeta
    scope: Literal["ALL", "OWN"]
    unassigned_tickets_in_range: int
    agents: list[AgentPerformanceItem]


class CustomerVolumeItem(BaseModel):
    customer_id: UUID
    full_name: str
    ticket_count: int
    open_tickets_count: int


class CustomerInsightsResponse(BaseModel):
    date_range: DateRangeMeta
    total_active_customers: int
    repeat_customers: int
    repeat_contact_rate: float
    top_customers: list[CustomerVolumeItem]


class AiSuggestionSummary(BaseModel):
    total_suggestions: int
    actionable_suggestions: int
    reviewed_suggestions: int
    pending_suggestions: int
    accepted_suggestions: int
    edited_suggestions: int
    rejected_suggestions: int
    no_relevant_context_count: int
    review_rate: float | None = None
    acceptance_rate: float | None = None
    edit_rate: float | None = None
    rejection_rate: float | None = None


class AiBreakdownRow(BaseModel):
    label: str
    total_suggestions: int
    actionable_suggestions: int
    reviewed: int
    pending: int
    accepted: int
    edited: int
    rejected: int
    no_relevant_context: int
    review_rate: float | None = None
    acceptance_rate: float | None = None
    edit_rate: float | None = None
    rejection_rate: float | None = None
    sample_size: int


class AiPredictionReviewStats(BaseModel):
    total_predictions: int
    total_classification_predictions: int
    total_sentiment_predictions: int
    manually_reviewed_predictions: int
    pending_review_predictions: int
    manual_review_coverage: float | None = None
    classification_reviewed_count: int
    classification_review_coverage: float | None = None
    sentiment_reviewed_count: int
    sentiment_review_coverage: float | None = None


class AiReviewTimeStats(BaseModel):
    reviewed_with_valid_timestamp_count: int
    avg_review_minutes: float | None = None
    median_review_minutes: float | None = None
    by_outcome: dict[str, float | None]


class AiPerformanceResponse(BaseModel):
    date_range: DateRangeMeta
    scope: Literal["ALL", "OWN"]
    summary: AiSuggestionSummary
    by_category: list[AiBreakdownRow]
    by_sentiment: list[AiBreakdownRow]
    prediction_review: AiPredictionReviewStats
    review_time: AiReviewTimeStats
    metric_definition: str
    limitations: list[str]
