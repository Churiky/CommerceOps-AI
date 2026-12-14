from functools import lru_cache
from pathlib import Path
import sys
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_prediction import AiPrediction
from app.models.membership import Membership
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.schemas.ai import AiPredictionResponse, ManualAiReviewRequest, TicketAnalyzeResponse

# Ensure repo root is importable for `ai/` modules when running from `backend/`
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ai.classification import TICKET_CATEGORIES  # noqa: E402
from ai.classification.predict import (  # noqa: E402
    ClassificationModelNotReadyError,
    TicketClassifierPredictor,
)
from ai.sentiment.predict import (  # noqa: E402
    SentimentModelNotReadyError,
    SentimentPredictor,
)


@lru_cache(maxsize=1)
def get_classifier_predictor() -> TicketClassifierPredictor:
    return TicketClassifierPredictor(_REPO_ROOT / "ai/artifacts/classification")


@lru_cache(maxsize=1)
def get_sentiment_predictor() -> SentimentPredictor:
    return SentimentPredictor(_REPO_ROOT / "ai/artifacts/sentiment")


def _get_ticket_or_404(db: Session, organization_id: UUID, ticket_id: UUID) -> Ticket:
    ticket = db.scalar(
        select(Ticket).where(Ticket.id == ticket_id, Ticket.organization_id == organization_id)
    )
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    return ticket


def _has_manual_review(db: Session, ticket_id: UUID, prediction_type: str) -> bool:
    existing = db.scalar(
        select(AiPrediction.id).where(
            AiPrediction.ticket_id == ticket_id,
            AiPrediction.prediction_type == prediction_type,
            AiPrediction.manual_reviewed.is_(True),
        )
    )
    return existing is not None


def run_ticket_classification(db: Session, membership: Membership, ticket_id: UUID) -> AiPredictionResponse:
    ticket = _get_ticket_or_404(db, membership.organization_id, ticket_id)
    try:
        predictor = get_classifier_predictor()
    except ClassificationModelNotReadyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    text = f"{ticket.subject}. {ticket.description}".strip()
    result = predictor.predict(text)

    manual_locked = _has_manual_review(db, ticket.id, "CLASSIFICATION")
    if not manual_locked:
        ticket.category = result["predicted_label"]

    pred = AiPrediction(
        organization_id=membership.organization_id,
        ticket_id=ticket.id,
        model_name=result["model_name"],
        model_version=result["model_version"],
        prediction_type="CLASSIFICATION",
        predicted_label=result["predicted_label"],
        prediction_metadata={
            "prediction_method": result["prediction_method"],
            "requires_review": result["requires_review"],
            "is_experimental": result.get("is_experimental", True),
            "skipped_ticket_overwrite": manual_locked,
        },
        manual_reviewed=False,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return AiPredictionResponse.model_validate(pred)


def run_ticket_sentiment(db: Session, membership: Membership, ticket_id: UUID) -> AiPredictionResponse:
    ticket = _get_ticket_or_404(db, membership.organization_id, ticket_id)
    try:
        predictor = get_sentiment_predictor()
    except SentimentModelNotReadyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))

    text = f"{ticket.subject}. {ticket.description}".strip()
    result = predictor.predict(text)

    manual_locked = _has_manual_review(db, ticket.id, "SENTIMENT")
    if not manual_locked:
        ticket.sentiment = result["predicted_label"]

    pred = AiPrediction(
        organization_id=membership.organization_id,
        ticket_id=ticket.id,
        model_name=result["model_name"],
        model_version=result["model_version"],
        prediction_type="SENTIMENT",
        predicted_label=result["predicted_label"],
        prediction_metadata={
            "prediction_method": result["prediction_method"],
            "requires_review": result["requires_review"],
            "skipped_ticket_overwrite": manual_locked,
        },
        manual_reviewed=False,
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return AiPredictionResponse.model_validate(pred)


def run_ticket_analyze(db: Session, membership: Membership, ticket_id: UUID) -> TicketAnalyzeResponse:
    cls_res = run_ticket_classification(db, membership, ticket_id)
    sent_res = run_ticket_sentiment(db, membership, ticket_id)
    return TicketAnalyzeResponse(classification=cls_res, sentiment=sent_res)


def submit_manual_ai_review(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
    payload: ManualAiReviewRequest,
) -> list[AiPredictionResponse]:
    ticket = _get_ticket_or_404(db, membership.organization_id, ticket_id)
    if membership.role == "AGENT" and ticket.assigned_user_id != membership.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agents can only review predictions on tickets assigned to them.",
        )

    created: list[AiPrediction] = []
    if payload.category is not None:
        if payload.category not in TICKET_CATEGORIES:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid ticket category.")
        prev_cat = ticket.category
        ticket.category = payload.category
        pred = AiPrediction(
            organization_id=membership.organization_id,
            ticket_id=ticket.id,
            model_name="manual_review",
            model_version="human",
            prediction_type="CLASSIFICATION",
            predicted_label=payload.category,
            prediction_metadata={"previous_value": prev_cat},
            manual_reviewed=True,
            reviewed_by_user_id=membership.user_id,
        )
        db.add(pred)
        db.add(
            TicketEvent(
                organization_id=membership.organization_id,
                ticket_id=ticket.id,
                actor_user_id=membership.user_id,
                event_type="AI_CATEGORY_REVIEWED",
                previous_value=prev_cat,
                new_value=payload.category,
            )
        )
        created.append(pred)

    if payload.sentiment is not None:
        prev_sent = ticket.sentiment
        ticket.sentiment = payload.sentiment
        pred = AiPrediction(
            organization_id=membership.organization_id,
            ticket_id=ticket.id,
            model_name="manual_review",
            model_version="human",
            prediction_type="SENTIMENT",
            predicted_label=payload.sentiment,
            prediction_metadata={"previous_value": prev_sent},
            manual_reviewed=True,
            reviewed_by_user_id=membership.user_id,
        )
        db.add(pred)
        db.add(
            TicketEvent(
                organization_id=membership.organization_id,
                ticket_id=ticket.id,
                actor_user_id=membership.user_id,
                event_type="AI_SENTIMENT_REVIEWED",
                previous_value=prev_sent,
                new_value=payload.sentiment,
            )
        )
        created.append(pred)

    if not created:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No review fields provided.")

    db.commit()
    for p in created:
        db.refresh(p)
    return [AiPredictionResponse.model_validate(p) for p in created]


def list_ticket_predictions(
    db: Session, organization_id: UUID, ticket_id: UUID
) -> list[AiPredictionResponse]:
    _get_ticket_or_404(db, organization_id, ticket_id)
    rows = db.scalars(
        select(AiPrediction)
        .where(AiPrediction.ticket_id == ticket_id, AiPrediction.organization_id == organization_id)
        .order_by(AiPrediction.created_at.desc())
    ).all()
    return [AiPredictionResponse.model_validate(r) for r in rows]
