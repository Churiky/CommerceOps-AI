from datetime import datetime, timedelta, timezone
from math import ceil
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased

from app.models.background_job import BackgroundJob
from app.models.knowledge_document import KnowledgeDocument
from app.schemas.background_job import JobDetailResponse, JobListItem, JobListResponse

PENDING_STALE_AFTER = timedelta(minutes=10)
RUNNING_STALE_AFTER = timedelta(minutes=30)
RETRY_LIMIT = 3

PUBLIC_ERRORS = {
    "SOURCE_MISSING": "Không tìm thấy file nguồn để xử lý.",
    "SOURCE_CHECKSUM_MISMATCH": "File nguồn không khớp với phiên bản đã lưu.",
    "DOCUMENT_VERSION_MISMATCH": "Phiên bản tài liệu không khớp với tác vụ.",
    "UNSUPPORTED_DOCUMENT": "Định dạng tài liệu không được hỗ trợ.",
    "FILE_INVALID": "File tài liệu không hợp lệ.",
    "FILE_TOO_LARGE": "File tài liệu vượt quá dung lượng cho phép.",
    "EXTRACTION_FAILED": "Không thể trích xuất nội dung tài liệu.",
    "EMBEDDING_PROVIDER_ERROR": "Dịch vụ embedding hiện không thể xử lý yêu cầu.",
    "STORAGE_UNAVAILABLE": "Dịch vụ lưu trữ hiện không thể truy cập file nguồn.",
    "DATABASE_ERROR": "Đã xảy ra lỗi khi lưu dữ liệu.",
    "ACTIVE_JOB_EXISTS": "Tài liệu đang có một tác vụ lập chỉ mục khác.",
    "RETRY_LIMIT_EXCEEDED": "Tác vụ đã đạt giới hạn số lần thử lại.",
    "RETRY_NOT_ALLOWED": "Tác vụ hiện không đủ điều kiện để thử lại.",
    "INTERNAL_ERROR": "Tác vụ không thể hoàn thành do lỗi hệ thống.",
}


def _public_error(error_code: str | None, raw_message: str | None) -> tuple[str | None, str | None]:
    if not error_code and not raw_message:
        return None, None
    code = error_code if error_code in PUBLIC_ERRORS else "INTERNAL_ERROR"
    return code, PUBLIC_ERRORS[code]


def safe_job_error(job: BackgroundJob) -> str | None:
    """Return only an allowlisted message for the legacy polling response."""
    return _public_error(job.error_code, job.error_message)[1]


def public_error_message(error_code: str) -> str:
    return PUBLIC_ERRORS.get(error_code, PUBLIC_ERRORS["INTERNAL_ERROR"])


def safe_stored_error_message(message: str | None) -> str | None:
    if message is None:
        return None
    if message in PUBLIC_ERRORS.values():
        return message
    return PUBLIC_ERRORS["INTERNAL_ERROR"]


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _timestamps(job: BackgroundJob, now: datetime) -> tuple[datetime, float | None, bool, str | None]:
    activity = job.updated_at or job.started_at or job.created_at
    last_activity = _utc(activity)
    stale_after = PENDING_STALE_AFTER if job.status == "PENDING" else RUNNING_STALE_AFTER
    stale = job.status in {"PENDING", "RUNNING"} and now - last_activity > stale_after
    reason = f"{job.status}_NO_ACTIVITY_OVER_{int(stale_after.total_seconds() // 60)}_MINUTES" if stale else None

    start = _utc(job.started_at) if job.started_at else None
    if start is None:
        duration = None
    elif job.status == "RUNNING":
        duration = max(0.0, (now - start).total_seconds())
    elif job.completed_at:
        duration = max(0.0, (_utc(job.completed_at) - start).total_seconds())
    else:
        duration = None
    return last_activity, duration, stale, reason


def _base_filters(
    organization_id: UUID,
    status_filter: str | None,
    job_type: str | None,
    resource_id: UUID | None,
    start_date: datetime | None,
    end_date: datetime | None,
) -> list:
    filters = [BackgroundJob.organization_id == organization_id]
    if status_filter:
        filters.append(BackgroundJob.status == status_filter)
    if job_type:
        filters.append(BackgroundJob.job_type == job_type)
    if resource_id:
        filters.append(BackgroundJob.resource_id == resource_id)
    if start_date:
        filters.append(BackgroundJob.created_at >= _utc(start_date))
    if end_date:
        filters.append(BackgroundJob.created_at <= _utc(end_date))
    return filters


def _item(job: BackgroundJob, display_name: str | None, document_version: int | None, child_count: int, now: datetime) -> JobListItem:
    last_activity, duration, stale, reason = _timestamps(job, now)
    error_code, public_message = _public_error(job.error_code, job.error_message)
    return JobListItem(
        id=job.id,
        job_type=job.job_type,
        resource_id=job.resource_id,
        document_display_name=display_name,
        document_version=document_version,
        status=job.status,
        retry_count=job.retry_count,
        retry_of_job_id=job.retry_of_job_id,
        retry_child_count=int(child_count or 0),
        created_at=job.created_at,
        updated_at=job.updated_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        duration_seconds=duration,
        last_activity_at=last_activity,
        stale_suspected=stale,
        stale_reason=reason,
        error_code=error_code,
        public_error_message=public_message,
    )


def _validate_dates(start_date: datetime | None, end_date: datetime | None) -> None:
    if start_date and end_date and _utc(end_date) < _utc(start_date):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="end_date must be on or after start_date.")


def list_jobs(
    db: Session,
    organization_id: UUID,
    *,
    status_filter: str | None = None,
    job_type: str | None = None,
    resource_id: UUID | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> JobListResponse:
    _validate_dates(start_date, end_date)
    if page < 1 or not 1 <= page_size <= 100:
        raise HTTPException(status_code=422, detail="Invalid pagination values.")

    filters = _base_filters(organization_id, status_filter, job_type, resource_id, start_date, end_date)
    total = int(db.scalar(select(func.count()).select_from(BackgroundJob).where(*filters)) or 0)
    child = aliased(BackgroundJob)
    child_count = (
        select(func.count(child.id))
        .where(child.retry_of_job_id == BackgroundJob.id, child.organization_id == organization_id)
        .correlate(BackgroundJob)
        .scalar_subquery()
    )
    query = (
        select(
            BackgroundJob,
            KnowledgeDocument.display_name,
            func.coalesce(BackgroundJob.document_version, KnowledgeDocument.version),
            child_count,
        )
        .outerjoin(
            KnowledgeDocument,
            and_(
                KnowledgeDocument.id == BackgroundJob.resource_id,
                KnowledgeDocument.organization_id == organization_id,
            ),
        )
        .where(*filters)
    )
    sort_column = getattr(BackgroundJob, sort_by)
    ordering = sort_column.asc() if sort_order == "asc" else sort_column.desc()
    rows = db.execute(query.order_by(ordering, BackgroundJob.id).offset((page - 1) * page_size).limit(page_size)).all()
    now = datetime.now(timezone.utc)
    items = [_item(job, name, version, count, now) for job, name, version, count in rows]
    return JobListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


def get_job_detail(db: Session, organization_id: UUID, job_id: UUID) -> JobDetailResponse:
    parent = aliased(BackgroundJob)
    child = aliased(BackgroundJob)
    child_count = (
        select(func.count(child.id))
        .where(child.retry_of_job_id == BackgroundJob.id, child.organization_id == organization_id)
        .correlate(BackgroundJob)
        .scalar_subquery()
    )
    row = db.execute(
        select(
            BackgroundJob,
            KnowledgeDocument.display_name,
            func.coalesce(BackgroundJob.document_version, KnowledgeDocument.version),
            child_count,
            parent.status,
        )
        .outerjoin(
            KnowledgeDocument,
            and_(KnowledgeDocument.id == BackgroundJob.resource_id, KnowledgeDocument.organization_id == organization_id),
        )
        .outerjoin(
            parent,
            and_(parent.id == BackgroundJob.retry_of_job_id, parent.organization_id == organization_id),
        )
        .where(BackgroundJob.id == job_id, BackgroundJob.organization_id == organization_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Background job not found.")
    job, name, version, count, parent_status = row
    return JobDetailResponse(**_item(job, name, version, count, datetime.now(timezone.utc)).model_dump(), retry_parent_status=parent_status)
