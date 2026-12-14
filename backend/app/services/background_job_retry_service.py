from uuid import UUID, uuid4

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.models.background_job import BackgroundJob
from app.models.knowledge_document import KnowledgeDocument
from app.schemas.background_job import RetryAcceptedResponse
from app.services.background_job_service import RETRY_LIMIT, public_error_message
from app.services.knowledge_service import (
    JobProcessingError,
    _job_source,
    _mark_indexing_job_failed,
    _read_source_bytes,
    _run_background_indexing_job,
)

ALLOWED_HANDLERS = {
    "KNOWLEDGE_INDEX": _run_background_indexing_job,
    "KNOWLEDGE_REINDEX": _run_background_indexing_job,
}


def retry_failed_background_job(
    db: Session,
    organization_id: UUID,
    job_id: UUID,
    background_tasks: BackgroundTasks,
) -> RetryAcceptedResponse:
    parent = db.execute(
        select(BackgroundJob).where(
            BackgroundJob.id == job_id,
            BackgroundJob.organization_id == organization_id,
        )
    ).scalar_one_or_none()
    if not parent:
        raise HTTPException(status_code=404, detail="Background job not found.")
    if parent.status != "FAILED":
        raise HTTPException(status_code=409, detail=public_error_message("RETRY_NOT_ALLOWED"))
    if parent.retry_count >= RETRY_LIMIT:
        raise HTTPException(status_code=409, detail=public_error_message("RETRY_LIMIT_EXCEEDED"))
    handler = ALLOWED_HANDLERS.get(parent.job_type)
    if handler is None:
        raise HTTPException(status_code=409, detail=public_error_message("RETRY_NOT_ALLOWED"))
    if db.scalar(
        select(BackgroundJob.id).where(
            BackgroundJob.organization_id == organization_id,
            BackgroundJob.retry_of_job_id == parent.id,
        )
    ):
        raise HTTPException(status_code=409, detail=public_error_message("RETRY_NOT_ALLOWED"))

    doc = db.execute(
        select(KnowledgeDocument).where(
            KnowledgeDocument.id == parent.resource_id,
            KnowledgeDocument.organization_id == organization_id,
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=422, detail=public_error_message("SOURCE_MISSING"))
    try:
        source_ref = _job_source(parent, doc)
    except JobProcessingError as exc:
        code_status = 503 if exc.error_code == "STORAGE_UNAVAILABLE" else 422
        raise HTTPException(status_code=code_status, detail=public_error_message(exc.error_code)) from exc
    version, checksum, provider, bucket, storage_path, source_path = source_ref
    parent_type = parent.job_type
    retry_count = parent.retry_count + 1
    db.rollback()

    try:
        _read_source_bytes(
            provider_name=provider,
            bucket=bucket,
            storage_path=storage_path,
            source_path=source_path,
            expected_checksum=checksum,
        )
    except JobProcessingError as exc:
        code_status = 503 if exc.error_code == "STORAGE_UNAVAILABLE" else 422
        raise HTTPException(status_code=code_status, detail=public_error_message(exc.error_code)) from exc

    parent = db.execute(
        select(BackgroundJob)
        .where(BackgroundJob.id == job_id, BackgroundJob.organization_id == organization_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if not parent:
        raise HTTPException(status_code=404, detail="Background job not found.")
    doc = db.execute(
        select(KnowledgeDocument)
        .where(
            KnowledgeDocument.id == parent.resource_id,
            KnowledgeDocument.organization_id == organization_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if not doc:
        db.rollback()
        raise HTTPException(status_code=422, detail=public_error_message("SOURCE_MISSING"))
    if (
        parent.status != "FAILED"
        or parent.retry_count + 1 != retry_count
        or parent.job_type != parent_type
        or parent.retry_count >= RETRY_LIMIT
        or db.scalar(
            select(BackgroundJob.id).where(
                BackgroundJob.organization_id == organization_id,
                BackgroundJob.retry_of_job_id == parent.id,
            )
        )
    ):
        db.rollback()
        raise HTTPException(status_code=409, detail=public_error_message("RETRY_NOT_ALLOWED"))
    try:
        if _job_source(parent, doc) != source_ref:
            db.rollback()
            raise HTTPException(status_code=422, detail=public_error_message("SOURCE_CHECKSUM_MISMATCH"))
    except JobProcessingError as exc:
        db.rollback()
        code_status = 503 if exc.error_code == "STORAGE_UNAVAILABLE" else 422
        raise HTTPException(status_code=code_status, detail=public_error_message(exc.error_code)) from exc

    if get_engine() is None:
        db.rollback()
        raise HTTPException(status_code=503, detail=public_error_message("DATABASE_ERROR"))

    child = BackgroundJob(
        id=uuid4(),
        organization_id=organization_id,
        job_type=parent_type,
        resource_id=doc.id,
        document_version=version,
        storage_provider=provider,
        storage_bucket=bucket,
        storage_path=storage_path,
        source_path=source_path,
        source_checksum=checksum,
        status="PENDING",
        retry_count=retry_count,
        retry_of_job_id=parent.id,
    )
    db.add(child)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=public_error_message("ACTIVE_JOB_EXISTS")) from exc
    db.refresh(child)

    try:
        background_tasks.add_task(handler, child.id)
    except Exception as exc:
        _mark_indexing_job_failed(db, child.id, None, "INTERNAL_ERROR")
        raise HTTPException(status_code=503, detail=public_error_message("INTERNAL_ERROR")) from exc
    return RetryAcceptedResponse(
        parent_job_id=parent.id,
        child_job_id=child.id,
        status="PENDING",
        job_type=child.job_type,
        resource_id=child.resource_id,
        document_version=version,
        retry_count=child.retry_count,
        message="Tác vụ retry đã được tiếp nhận và đang chờ thực thi.",
    )
