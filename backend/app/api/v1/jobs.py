from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_workspace_role
from app.models.membership import Membership
from app.schemas.background_job import (
    JobDetailResponse,
    JobListResponse,
    JobSortField,
    JobSortOrder,
    JobStatusFilter,
    JobTypeFilter,
    RetryAcceptedResponse,
)
from app.services.background_job_retry_service import retry_failed_background_job
from app.services.background_job_service import get_job_detail, list_jobs

router = APIRouter(prefix="/workspaces/{workspace_id}/jobs", tags=["background-jobs"])
JobManager = Annotated[Membership, Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER"))]
JobRetryAdmin = Annotated[Membership, Depends(require_workspace_role("OWNER", "ADMIN"))]


@router.get("", response_model=JobListResponse)
def list_jobs_endpoint(
    workspace_id: UUID,
    membership: JobManager,
    db: Session = Depends(get_db),
    status_filter: JobStatusFilter | None = Query(default=None, alias="status"),
    job_type: JobTypeFilter | None = Query(default=None),
    resource_id: UUID | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: JobSortField = Query(default="created_at"),
    sort_order: JobSortOrder = Query(default="desc"),
) -> JobListResponse:
    return list_jobs(
        db,
        membership.organization_id,
        status_filter=status_filter,
        job_type=job_type,
        resource_id=resource_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{job_id}", response_model=JobDetailResponse)
def job_detail_endpoint(
    workspace_id: UUID,
    job_id: UUID,
    membership: JobManager,
    db: Session = Depends(get_db),
) -> JobDetailResponse:
    return get_job_detail(db, membership.organization_id, job_id)


@router.post("/{job_id}/retry", response_model=RetryAcceptedResponse, status_code=status.HTTP_202_ACCEPTED)
def retry_job_endpoint(
    workspace_id: UUID,
    job_id: UUID,
    membership: JobRetryAdmin,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> RetryAcceptedResponse:
    return retry_failed_background_job(
        db=db,
        organization_id=membership.organization_id,
        job_id=job_id,
        background_tasks=background_tasks,
    )
