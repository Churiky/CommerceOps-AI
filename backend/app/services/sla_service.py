from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.membership import Membership
from app.models.sla_config import DEFAULT_SLA_TARGETS, SlaConfig, default_targets_copy
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.user import User
from app.schemas.sla import (
    SlaConfigResponse,
    SlaConfigUpdateRequest,
    SlaOverviewResponse,
    SlaStatusLiteral,
    SlaTargetsMap,
    TicketSlaItem,
    TicketSlaListResponse,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_or_init_sla_config(db: Session, organization_id: UUID) -> SlaConfig:
    cfg = db.scalar(select(SlaConfig).where(SlaConfig.organization_id == organization_id))
    if cfg is None:
        cfg = SlaConfig(
            organization_id=organization_id,
            enabled=False,
            targets_json=default_targets_copy(),
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def _active_backlog_without_sla_count(db: Session, organization_id: UUID) -> int:
    return int(
        db.scalar(
            select(func.count(Ticket.id)).where(
                Ticket.organization_id == organization_id,
                Ticket.status.in_(["OPEN", "IN_PROGRESS", "PENDING"]),
                Ticket.resolution_due_at.is_(None),
            )
        )
        or 0
    )


def get_sla_config(db: Session, organization_id: UUID) -> SlaConfigResponse:
    cfg = _get_or_init_sla_config(db, organization_id)
    backlog_cnt = _active_backlog_without_sla_count(db, organization_id)
    return SlaConfigResponse(
        id=cfg.id,
        organization_id=cfg.organization_id,
        enabled=cfg.enabled,
        targets=SlaTargetsMap.model_validate(cfg.targets_json or DEFAULT_SLA_TARGETS),
        active_backlog_without_sla=backlog_cnt,
        updated_by_user_id=cfg.updated_by_user_id,
        updated_at=cfg.updated_at,
    )


def update_sla_config(
    db: Session,
    membership: Membership,
    payload: SlaConfigUpdateRequest,
) -> SlaConfigResponse:
    cfg = _get_or_init_sla_config(db, membership.organization_id)
    cfg.enabled = payload.enabled
    cfg.targets_json = payload.targets.model_dump()
    cfg.updated_by_user_id = membership.user_id

    if payload.enabled and payload.initialize_active_backlog:
        active_tickets = db.scalars(
            select(Ticket).where(
                Ticket.organization_id == membership.organization_id,
                Ticket.status.in_(["OPEN", "IN_PROGRESS", "PENDING"]),
                Ticket.resolution_due_at.is_(None),
            )
        ).all()
        for ticket in active_tickets:
            _apply_targets_to_ticket(ticket, cfg.targets_json)

    db.commit()
    db.refresh(cfg)
    return get_sla_config(db, membership.organization_id)


def _apply_targets_to_ticket(ticket: Ticket, targets_json: dict) -> None:
    priority_cfg = targets_json.get(ticket.priority) or DEFAULT_SLA_TARGETS["MEDIUM"]
    fr_mins = int(priority_cfg["first_response_minutes"])
    res_mins = int(priority_cfg["resolution_minutes"])
    created_at = _ensure_utc(ticket.created_at) or _utcnow()

    ticket.first_response_target_minutes = fr_mins
    ticket.resolution_target_minutes = res_mins
    ticket.first_response_due_at = created_at + timedelta(minutes=fr_mins)
    ticket.resolution_due_at = created_at + timedelta(minutes=res_mins)


def apply_sla_snapshot_for_new_ticket(db: Session, ticket: Ticket) -> None:
    """Attach SLA deadlines on ticket creation if organization SLA is enabled."""
    cfg = db.scalar(select(SlaConfig).where(SlaConfig.organization_id == ticket.organization_id))
    if cfg is None or not cfg.enabled:
        return
    _apply_targets_to_ticket(ticket, cfg.targets_json or DEFAULT_SLA_TARGETS)


def update_sla_on_priority_change(
    db: Session,
    ticket: Ticket,
    new_priority: str,
    actor_user_id: UUID,
) -> None:
    """Recalculate SLA deadlines from ticket.created_at when priority changes."""
    cfg = db.scalar(select(SlaConfig).where(SlaConfig.organization_id == ticket.organization_id))
    has_snapshot = ticket.resolution_due_at is not None or ticket.first_response_due_at is not None
    if not has_snapshot and (cfg is None or not cfg.enabled):
        return

    targets = (cfg.targets_json if cfg else None) or DEFAULT_SLA_TARGETS
    priority_cfg = targets.get(new_priority) or DEFAULT_SLA_TARGETS["MEDIUM"]
    fr_mins = int(priority_cfg["first_response_minutes"])
    res_mins = int(priority_cfg["resolution_minutes"])
    created_at = _ensure_utc(ticket.created_at) or _utcnow()

    ticket.first_response_target_minutes = fr_mins
    ticket.resolution_target_minutes = res_mins
    ticket.first_response_due_at = created_at + timedelta(minutes=fr_mins)
    ticket.resolution_due_at = created_at + timedelta(minutes=res_mins)
    db.add(
        TicketEvent(
            organization_id=ticket.organization_id,
            ticket_id=ticket.id,
            actor_user_id=actor_user_id,
            event_type="SLA_UPDATED",
            new_value=new_priority,
            metadata_json={
                "first_response_target_minutes": fr_mins,
                "resolution_target_minutes": res_mins,
            },
        )
    )


def _evaluate_metric_sla(
    actual_at: datetime | None,
    due_at: datetime | None,
    target_minutes: int | None,
    now: datetime,
) -> tuple[SlaStatusLiteral, int | None]:
    if due_at is None or target_minutes is None:
        return "NOT_APPLICABLE", None

    due_utc = _ensure_utc(due_at)
    assert due_utc is not None
    actual_utc = _ensure_utc(actual_at)

    if actual_utc is not None:
        return ("COMPLETED" if actual_utc <= due_utc else "BREACHED"), None

    remaining_seconds = int((due_utc - now).total_seconds())
    if remaining_seconds < 0:
        return "BREACHED", remaining_seconds
    at_risk_threshold = 0.2 * (target_minutes * 60)
    if remaining_seconds <= at_risk_threshold:
        return "AT_RISK", remaining_seconds
    return "ON_TRACK", remaining_seconds


def compute_overall_sla_status(
    fr_status: SlaStatusLiteral,
    res_status: SlaStatusLiteral,
) -> SlaStatusLiteral:
    if fr_status == "NOT_APPLICABLE" and res_status == "NOT_APPLICABLE":
        return "NOT_APPLICABLE"
    if fr_status == "BREACHED" or res_status == "BREACHED":
        return "BREACHED"
    if fr_status == "AT_RISK" or res_status == "AT_RISK":
        return "AT_RISK"
    active_statuses = [s for s in (fr_status, res_status) if s != "NOT_APPLICABLE"]
    if active_statuses and all(s == "COMPLETED" for s in active_statuses):
        return "COMPLETED"
    return "ON_TRACK"


def build_ticket_sla_item(
    ticket: Ticket,
    customer_name: str | None = None,
    assignee_name: str | None = None,
    now: datetime | None = None,
) -> TicketSlaItem:
    ref_now = _ensure_utc(now) or _utcnow()
    fr_status, fr_rem = _evaluate_metric_sla(
        ticket.first_response_at,
        ticket.first_response_due_at,
        ticket.first_response_target_minutes,
        ref_now,
    )
    res_status, res_rem = _evaluate_metric_sla(
        ticket.resolved_at,
        ticket.resolution_due_at,
        ticket.resolution_target_minutes,
        ref_now,
    )
    return TicketSlaItem(
        ticket_id=ticket.id,
        subject=ticket.subject,
        status=ticket.status,
        priority=ticket.priority,
        assigned_user_id=ticket.assigned_user_id,
        assignee_name=assignee_name,
        customer_name=customer_name,
        created_at=_ensure_utc(ticket.created_at) or ref_now,
        first_response_target_minutes=ticket.first_response_target_minutes,
        resolution_target_minutes=ticket.resolution_target_minutes,
        first_response_due_at=_ensure_utc(ticket.first_response_due_at),
        resolution_due_at=_ensure_utc(ticket.resolution_due_at),
        first_response_at=_ensure_utc(ticket.first_response_at),
        resolved_at=_ensure_utc(ticket.resolved_at),
        first_response_status=fr_status,
        resolution_status=res_status,
        overall_status=compute_overall_sla_status(fr_status, res_status),
        first_response_remaining_seconds=fr_rem,
        resolution_remaining_seconds=res_rem,
    )


def get_sla_overview(db: Session, organization_id: UUID) -> SlaOverviewResponse:
    cfg = _get_or_init_sla_config(db, organization_id)
    tracked_tickets = db.scalars(
        select(Ticket).where(
            Ticket.organization_id == organization_id,
            Ticket.resolution_due_at.is_not(None),
        )
    ).all()

    now = _utcnow()
    fr_completed_total = 0
    fr_completed_on_time = 0
    fr_at_risk = 0
    fr_breached = 0
    fr_minutes_sum = 0.0

    res_completed_total = 0
    res_completed_on_time = 0
    res_at_risk = 0
    res_breached = 0
    res_minutes_sum = 0.0

    for ticket in tracked_tickets:
        item = build_ticket_sla_item(ticket, now=now)
        created_utc = _ensure_utc(ticket.created_at)

        if ticket.first_response_at is not None and created_utc is not None:
            fr_completed_total += 1
            fr_at_utc = _ensure_utc(ticket.first_response_at)
            assert fr_at_utc is not None
            fr_minutes_sum += max(0.0, (fr_at_utc - created_utc).total_seconds() / 60.0)
            if item.first_response_status == "COMPLETED":
                fr_completed_on_time += 1

        if item.first_response_status == "AT_RISK":
            fr_at_risk += 1
        elif item.first_response_status == "BREACHED":
            fr_breached += 1

        if ticket.resolved_at is not None and created_utc is not None:
            res_completed_total += 1
            res_at_utc = _ensure_utc(ticket.resolved_at)
            assert res_at_utc is not None
            res_minutes_sum += max(0.0, (res_at_utc - created_utc).total_seconds() / 60.0)
            if item.resolution_status == "COMPLETED":
                res_completed_on_time += 1

        if item.resolution_status == "AT_RISK":
            res_at_risk += 1
        elif item.resolution_status == "BREACHED":
            res_breached += 1

    return SlaOverviewResponse(
        enabled=cfg.enabled,
        total_tracked_tickets=len(tracked_tickets),
        first_response_completed_count=fr_completed_total,
        first_response_compliance_rate=(
            round((fr_completed_on_time / fr_completed_total) * 100.0, 2)
            if fr_completed_total > 0
            else None
        ),
        resolution_completed_count=res_completed_total,
        resolution_compliance_rate=(
            round((res_completed_on_time / res_completed_total) * 100.0, 2)
            if res_completed_total > 0
            else None
        ),
        first_response_at_risk=fr_at_risk,
        first_response_breached=fr_breached,
        resolution_at_risk=res_at_risk,
        resolution_breached=res_breached,
        avg_first_response_minutes=(
            round(fr_minutes_sum / fr_completed_total, 2) if fr_completed_total > 0 else None
        ),
        avg_resolution_minutes=(
            round(res_minutes_sum / res_completed_total, 2) if res_completed_total > 0 else None
        ),
    )


def list_sla_tickets(
    db: Session,
    membership: Membership,
    priority: str | None = None,
    assignee_id: UUID | None = None,
    first_response_status: SlaStatusLiteral | None = None,
    resolution_status: SlaStatusLiteral | None = None,
    page: int = 1,
    page_size: int = 20,
) -> TicketSlaListResponse:
    stmt = (
        select(Ticket, Customer.full_name, User.full_name)
        .join(Customer, Customer.id == Ticket.customer_id)
        .outerjoin(User, User.id == Ticket.assigned_user_id)
        .where(Ticket.organization_id == membership.organization_id)
        .order_by(Ticket.created_at.desc())
    )
    if membership.role == "AGENT":
        stmt = stmt.where(Ticket.assigned_user_id == membership.user_id)
    elif assignee_id is not None:
        stmt = stmt.where(Ticket.assigned_user_id == assignee_id)

    if priority:
        stmt = stmt.where(Ticket.priority == priority)

    rows = db.execute(stmt).all()
    now = _utcnow()
    items: list[TicketSlaItem] = []
    for ticket, customer_name, assignee_name in rows:
        item = build_ticket_sla_item(
            ticket,
            customer_name=customer_name,
            assignee_name=assignee_name,
            now=now,
        )
        if first_response_status and item.first_response_status != first_response_status:
            continue
        if resolution_status and item.resolution_status != resolution_status:
            continue
        items.append(item)

    total = len(items)
    start = (page - 1) * page_size
    return TicketSlaListResponse(
        items=items[start : start + page_size],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_ticket_sla_detail(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
) -> TicketSlaItem:
    row = db.execute(
        select(Ticket, Customer.full_name, User.full_name)
        .join(Customer, Customer.id == Ticket.customer_id)
        .outerjoin(User, User.id == Ticket.assigned_user_id)
        .where(Ticket.id == ticket_id, Ticket.organization_id == membership.organization_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    ticket, customer_name, assignee_name = row
    if membership.role == "AGENT" and ticket.assigned_user_id != membership.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agents can only view SLA for tickets assigned to them.",
        )
    return build_ticket_sla_item(ticket, customer_name=customer_name, assignee_name=assignee_name)
