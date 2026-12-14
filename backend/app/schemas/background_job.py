from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

JobTypeFilter = Literal["KNOWLEDGE_INDEX", "KNOWLEDGE_REINDEX"]


class JobListItem(BaseModel):
    id: UUID
    job_type: str
    resource_id: UUID
    document_display_name: str | None
    document_version: int | None
    status: str
    retry_count: int
    retry_of_job_id: UUID | None
    retry_child_count: int
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    duration_seconds: float | None
    last_activity_at: datetime
    stale_suspected: bool
    stale_reason: str | None
    error_code: str | None
    public_error_message: str | None


class JobDetailResponse(JobListItem):
    retry_parent_status: str | None


class RetryAcceptedResponse(BaseModel):
    parent_job_id: UUID
    child_job_id: UUID
    status: Literal["PENDING"]
    job_type: JobTypeFilter
    resource_id: UUID
    document_version: int
    retry_count: int
    message: str


class JobListResponse(BaseModel):
    items: list[JobListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


JobStatusFilter = Literal["PENDING", "RUNNING", "COMPLETED", "FAILED"]
JobSortField = Literal[
    "created_at", "updated_at", "started_at", "completed_at", "status", "job_type", "retry_count"
]
JobSortOrder = Literal["asc", "desc"]
