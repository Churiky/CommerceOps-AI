from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.knowledge import (
    AiSuggestionResponse,
    BackgroundJobResponse,
    KnowledgeDocumentListResponse,
    KnowledgeDocumentResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeUploadResponse,
    SuggestReplyRequest,
    SuggestionReviewRequest,
)
from app.services.knowledge_service import (
    delete_knowledge_document,
    generate_ticket_reply,
    get_background_job,
    get_knowledge_document,
    list_knowledge_documents,
    list_ticket_suggestions,
    reindex_knowledge_document,
    review_ai_suggestion,
    search_knowledge,
    upload_knowledge_document,
)

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["knowledge-rag"])


@router.get("/knowledge/documents", response_model=KnowledgeDocumentListResponse)
def list_documents_endpoint(
    workspace_id: UUID,
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentListResponse:
    return list_knowledge_documents(
        db=db,
        organization_id=membership.organization_id,
        search=search,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/knowledge/documents",
    response_model=KnowledgeUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document_endpoint(
    workspace_id: UUID,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sync: bool = Query(default=False),
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> KnowledgeUploadResponse:
    content_bytes = await file.read()
    return upload_knowledge_document(
        db=db,
        membership=membership,
        filename=file.filename or "document",
        content_bytes=content_bytes,
        mime_type=file.content_type,
        background_tasks=background_tasks,
        run_sync=sync,
    )


@router.get("/knowledge/documents/{document_id}", response_model=KnowledgeDocumentResponse)
def get_document_endpoint(
    workspace_id: UUID,
    document_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    return get_knowledge_document(db=db, organization_id=membership.organization_id, document_id=document_id)


@router.delete("/knowledge/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document_endpoint(
    workspace_id: UUID,
    document_id: UUID,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> None:
    delete_knowledge_document(db=db, organization_id=membership.organization_id, document_id=document_id)


@router.post("/knowledge/documents/{document_id}/reindex", response_model=BackgroundJobResponse)
def reindex_document_endpoint(
    workspace_id: UUID,
    document_id: UUID,
    background_tasks: BackgroundTasks,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> BackgroundJobResponse:
    return reindex_knowledge_document(
        db=db,
        organization_id=membership.organization_id,
        document_id=document_id,
        background_tasks=background_tasks,
    )


@router.get("/knowledge/jobs/{job_id}", response_model=BackgroundJobResponse)
def get_job_endpoint(
    workspace_id: UUID,
    job_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> BackgroundJobResponse:
    return get_background_job(db=db, organization_id=membership.organization_id, job_id=job_id)


@router.post("/knowledge/search", response_model=KnowledgeSearchResponse)
def search_knowledge_endpoint(
    workspace_id: UUID,
    payload: KnowledgeSearchRequest,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> KnowledgeSearchResponse:
    return search_knowledge(
        db=db,
        organization_id=membership.organization_id,
        query=payload.query,
        top_k=payload.top_k,
        similarity_threshold=payload.similarity_threshold,
    )


@router.post("/tickets/{ticket_id}/suggest-reply", response_model=AiSuggestionResponse)
def suggest_reply_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    payload: SuggestReplyRequest = SuggestReplyRequest(),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AiSuggestionResponse:
    return generate_ticket_reply(
        db=db,
        membership=membership,
        ticket_id=ticket_id,
        payload=payload,
    )


@router.get("/tickets/{ticket_id}/ai-suggestions", response_model=list[AiSuggestionResponse])
def list_suggestions_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> list[AiSuggestionResponse]:
    return list_ticket_suggestions(db=db, organization_id=membership.organization_id, ticket_id=ticket_id)


@router.post(
    "/tickets/{ticket_id}/ai-suggestions/{suggestion_id}/review",
    response_model=AiSuggestionResponse,
)
def review_suggestion_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    suggestion_id: UUID,
    payload: SuggestionReviewRequest,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AiSuggestionResponse:
    return review_ai_suggestion(
        db=db,
        membership=membership,
        ticket_id=ticket_id,
        suggestion_id=suggestion_id,
        payload=payload,
    )
