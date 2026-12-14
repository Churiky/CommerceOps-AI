from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership
from app.models.membership import Membership
from app.schemas.ai import AiPredictionResponse, ManualAiReviewRequest, TicketAnalyzeResponse
from app.services.ai_inference_service import (
    list_ticket_predictions,
    run_ticket_analyze,
    run_ticket_classification,
    run_ticket_sentiment,
    submit_manual_ai_review,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/tickets/{ticket_id}", tags=["ai-ml"])


@router.post("/classify", response_model=AiPredictionResponse)
def classify_ticket_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AiPredictionResponse:
    return run_ticket_classification(db, membership, ticket_id)


@router.post("/analyze-sentiment", response_model=AiPredictionResponse)
def analyze_sentiment_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AiPredictionResponse:
    return run_ticket_sentiment(db, membership, ticket_id)


@router.post("/analyze", response_model=TicketAnalyzeResponse)
def analyze_ticket_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketAnalyzeResponse:
    return run_ticket_analyze(db, membership, ticket_id)


@router.patch("/ai-review", response_model=list[AiPredictionResponse])
def manual_ai_review_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    payload: ManualAiReviewRequest,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> list[AiPredictionResponse]:
    return submit_manual_ai_review(db, membership, ticket_id, payload)


@router.get("/predictions", response_model=list[AiPredictionResponse])
def list_ticket_predictions_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> list[AiPredictionResponse]:
    return list_ticket_predictions(db, membership.organization_id, ticket_id)
