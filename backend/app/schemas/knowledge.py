from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class KnowledgeDocumentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    original_filename: str
    display_name: str
    file_type: str
    mime_type: str
    file_size: int
    storage_provider: str
    source_path: str | None
    checksum: str
    status: str
    version: int
    is_active_version: bool
    chunk_count: int = 0
    last_error: str | None
    created_at: datetime
    updated_at: datetime
    indexed_at: datetime | None


class KnowledgeDocumentListResponse(BaseModel):
    items: list[KnowledgeDocumentResponse]
    total: int
    page: int
    page_size: int


class BackgroundJobResponse(BaseModel):
    id: UUID
    organization_id: UUID
    job_type: str
    resource_id: UUID
    status: str
    retry_count: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class KnowledgeUploadResponse(BaseModel):
    document: KnowledgeDocumentResponse
    job: BackgroundJobResponse | None = None
    deduplicated: bool = False


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    similarity_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class KnowledgeSearchHit(BaseModel):
    document_id: UUID
    chunk_id: UUID
    filename: str
    heading: str | None
    content: str
    page_number: int | None
    document_version: int
    similarity_score: float
    source_metadata: dict[str, Any] | None = None


class KnowledgeSearchResponse(BaseModel):
    status: Literal["OK", "NO_RELEVANT_CONTEXT"]
    query: str
    embedding_model: str
    top_k: int
    similarity_threshold: float
    hits: list[KnowledgeSearchHit]


class CitationItem(BaseModel):
    document_id: UUID
    chunk_id: UUID
    filename: str
    heading: str | None = None
    page_number: int | None = None
    excerpt: str
    similarity_score: float


class SuggestReplyRequest(BaseModel):
    custom_query: str | None = Field(default=None, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)


class AiSuggestionResponse(BaseModel):
    id: UUID
    organization_id: UUID
    ticket_id: UUID
    status: str
    suggestion_content: str
    final_content: str | None = None
    citations: list[CitationItem]
    embedding_model: str
    generation_model: str | None = None
    retrieval_metadata: dict[str, Any] | None = None
    requires_human_review: bool = True
    approved_by: UUID | None = None
    approved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class SuggestionReviewRequest(BaseModel):
    action: Literal["ACCEPT", "EDIT", "REJECT"]
    edited_content: str | None = Field(default=None, max_length=8000)
