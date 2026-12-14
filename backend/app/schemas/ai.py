from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AiPredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    ticket_id: UUID
    model_name: str
    model_version: str
    prediction_type: Literal["CLASSIFICATION", "SENTIMENT"]
    predicted_label: str
    prediction_metadata: dict[str, Any] | None = None
    manual_reviewed: bool
    reviewed_by_user_id: UUID | None = None
    created_at: datetime


class TicketAnalyzeResponse(BaseModel):
    classification: AiPredictionResponse
    sentiment: AiPredictionResponse


class ManualAiReviewRequest(BaseModel):
    category: str | None = None
    sentiment: Literal["POSITIVE", "NEUTRAL", "NEGATIVE"] | None = None
