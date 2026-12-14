from __future__ import annotations

from pathlib import Path
import sys
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ai_prediction import AiPrediction
from app.models.membership import Membership
from app.models.routing_config import DEFAULT_PRIORITY_WEIGHTS, RoutingConfig, default_weights_copy
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.user import User
from app.schemas.routing import (
    AgentWorkloadItem,
    PriorityWeightsSchema,
    RoutingAssignRequest,
    RoutingAssignResponse,
    RoutingCandidateSummary,
    RoutingConfigResponse,
    RoutingConfigUpdateRequest,
    RoutingSuggestionResponse,
    WorkloadListResponse,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai.classification import TICKET_CATEGORIES  # noqa: E402

ACTIVE_ROUTING_STATUSES = ("OPEN", "IN_PROGRESS", "PENDING")


def _get_or_init_routing_config(db: Session, organization_id: UUID) -> RoutingConfig:
    cfg = db.scalar(select(RoutingConfig).where(RoutingConfig.organization_id == organization_id))
    if cfg is None:
        cfg = RoutingConfig(
            organization_id=organization_id,
            auto_assign_enabled=False,
            max_active_workload=20,
            priority_weights=default_weights_copy(),
            category_specialist_map={},
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def _serialize_config(cfg: RoutingConfig) -> RoutingConfigResponse:
    raw_map = cfg.category_specialist_map or {}
    parsed_map = {str(k): [UUID(str(uid)) for uid in v] for k, v in raw_map.items()}
    return RoutingConfigResponse(
        id=cfg.id,
        organization_id=cfg.organization_id,
        auto_assign_enabled=cfg.auto_assign_enabled,
        max_active_workload=cfg.max_active_workload,
        priority_weights=PriorityWeightsSchema.model_validate(cfg.priority_weights or DEFAULT_PRIORITY_WEIGHTS),
        category_specialist_map=parsed_map,
        updated_by_user_id=cfg.updated_by_user_id,
        updated_at=cfg.updated_at,
    )


def get_routing_config(db: Session, organization_id: UUID) -> RoutingConfigResponse:
    cfg = _get_or_init_routing_config(db, organization_id)
    return _serialize_config(cfg)


def update_routing_config(
    db: Session,
    membership: Membership,
    payload: RoutingConfigUpdateRequest,
) -> RoutingConfigResponse:
    # Validate category keys & specialist memberships within workspace
    agent_ids = set(
        db.scalars(
            select(Membership.user_id).where(
                Membership.organization_id == membership.organization_id,
                Membership.role == "AGENT",
            )
        ).all()
    )

    cleaned_map: dict[str, list[str]] = {}
    for category, user_ids in payload.category_specialist_map.items():
        cat_upper = category.strip().upper()
        if cat_upper not in TICKET_CATEGORIES:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid ticket category '{category}' in specialist map.",
            )
        deduped: list[str] = []
        seen: set[UUID] = set()
        for uid in user_ids:
            if uid not in agent_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Specialist user '{uid}' must be an AGENT member of this workspace.",
                )
            if uid not in seen:
                seen.add(uid)
                deduped.append(str(uid))
        if deduped:
            cleaned_map[cat_upper] = deduped

    cfg = _get_or_init_routing_config(db, membership.organization_id)
    cfg.auto_assign_enabled = payload.auto_assign_enabled
    cfg.max_active_workload = payload.max_active_workload
    cfg.priority_weights = payload.priority_weights.model_dump()
    cfg.category_specialist_map = cleaned_map
    cfg.updated_by_user_id = membership.user_id
    db.commit()
    db.refresh(cfg)
    return _serialize_config(cfg)


def _compute_agent_workloads(
    db: Session,
    organization_id: UUID,
    cfg: RoutingConfig,
    only_user_id: UUID | None = None,
) -> list[AgentWorkloadItem]:
    weights = cfg.priority_weights or DEFAULT_PRIORITY_WEIGHTS
    max_wl = int(cfg.max_active_workload)

    member_stmt = (
        select(Membership.user_id, Membership.role, User.full_name)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == organization_id, Membership.role == "AGENT")
        .order_by(User.full_name.asc())
    )
    if only_user_id is not None:
        member_stmt = member_stmt.where(Membership.user_id == only_user_id)
    agents = db.execute(member_stmt).all()

    ticket_stmt = (
        select(Ticket.assigned_user_id, Ticket.priority, func.count(Ticket.id))
        .where(
            Ticket.organization_id == organization_id,
            Ticket.status.in_(ACTIVE_ROUTING_STATUSES),
            Ticket.assigned_user_id.is_not(None),
        )
        .group_by(Ticket.assigned_user_id, Ticket.priority)
    )
    if only_user_id is not None:
        ticket_stmt = ticket_stmt.where(Ticket.assigned_user_id == only_user_id)
    counts_by_agent: dict[UUID, tuple[int, int]] = {}
    for uid, prio, cnt in db.execute(ticket_stmt).all():
        prev_cnt, prev_wl = counts_by_agent.get(uid, (0, 0))
        w = int(weights.get(prio, 1))
        counts_by_agent[uid] = (prev_cnt + int(cnt), prev_wl + int(cnt) * w)

    items: list[AgentWorkloadItem] = []
    for uid, role, full_name in agents:
        active_cnt, weighted_wl = counts_by_agent.get(uid, (0, 0))
        remaining = max(0, max_wl - weighted_wl)
        pct = round(min(100.0, (weighted_wl / max_wl) * 100.0), 2) if max_wl > 0 else 100.0
        items.append(
            AgentWorkloadItem(
                user_id=uid,
                full_name=full_name,
                role=role,
                assigned_active_tickets=active_cnt,
                weighted_workload=weighted_wl,
                max_workload=max_wl,
                remaining_capacity=remaining,
                workload_percentage=pct,
                eligible=weighted_wl < max_wl,
            )
        )
    return items


def get_workload_summary(db: Session, membership: Membership) -> WorkloadListResponse:
    cfg = _get_or_init_routing_config(db, membership.organization_id)
    is_own = membership.role == "AGENT"
    items = _compute_agent_workloads(
        db,
        membership.organization_id,
        cfg,
        only_user_id=membership.user_id if is_own else None,
    )
    return WorkloadListResponse(
        scope="OWN" if is_own else "ALL",
        max_active_workload=cfg.max_active_workload,
        agents=items,
    )


def _resolve_effective_category(db: Session, ticket: Ticket) -> str | None:
    if ticket.category:
        return ticket.category
    pred = db.scalar(
        select(AiPrediction.predicted_label)
        .where(
            AiPrediction.organization_id == ticket.organization_id,
            AiPrediction.ticket_id == ticket.id,
            AiPrediction.prediction_type == "CLASSIFICATION",
        )
        .order_by(AiPrediction.created_at.desc())
        .limit(1)
    )
    return pred


def _score_candidate(current_wl: int, max_wl: int, specialist_match: bool) -> tuple[float, float, float]:
    wl_score = round(100.0 * max(0.0, 1.0 - (current_wl / max_wl)), 2) if max_wl > 0 else 0.0
    bonus = 10.0 if specialist_match else 0.0
    total = round(min(100.0, wl_score + bonus), 2)
    return wl_score, bonus, total


def _evaluate_routing_for_ticket(
    db: Session,
    ticket: Ticket,
    cfg: RoutingConfig,
) -> RoutingSuggestionResponse:
    weights = cfg.priority_weights or DEFAULT_PRIORITY_WEIGHTS
    prio_weight = int(weights.get(ticket.priority, 1))
    effective_category = _resolve_effective_category(db, ticket)

    if ticket.assigned_user_id is not None:
        return RoutingSuggestionResponse(
            ticket_id=ticket.id,
            recommendation_status="ALREADY_ASSIGNED",
            recommended_agent_id=ticket.assigned_user_id,
            max_workload=cfg.max_active_workload,
            ticket_priority_weight=prio_weight,
            effective_category=effective_category,
            manual_approval_required=True,
            reasons=["Ticket đã có nhân viên phụ trách; hệ thống không tự động đề xuất ghi đè."],
        )

    workloads = _compute_agent_workloads(db, ticket.organization_id, cfg)
    if not workloads:
        return RoutingSuggestionResponse(
            ticket_id=ticket.id,
            recommendation_status="NO_ELIGIBLE_AGENTS",
            max_workload=cfg.max_active_workload,
            ticket_priority_weight=prio_weight,
            effective_category=effective_category,
            manual_approval_required=True,
            reasons=["Workspace chưa có thành viên vai trò AGENT để phân công."],
        )

    spec_ids = set(
        str(uid)
        for uid in (cfg.category_specialist_map or {}).get(effective_category or "", [])
    )

    candidates: list[RoutingCandidateSummary] = []
    eligible_pool: list[tuple[AgentWorkloadItem, bool, float, float, float]] = []
    for item in workloads:
        is_spec = str(item.user_id) in spec_ids
        wl_score, bonus, total_score = _score_candidate(
            item.weighted_workload, item.max_workload, is_spec
        )
        projected = item.weighted_workload + prio_weight
        can_take = item.eligible and projected <= item.max_workload
        excluded_reason = (
            None
            if can_take
            else (
                f"Đạt ngưỡng workload ({item.weighted_workload}/{item.max_workload})."
                if not item.eligible
                else f"Workload dự kiến sau khi nhận ({projected}/{item.max_workload}) vượt ngưỡng."
            )
        )
        candidates.append(
            RoutingCandidateSummary(
                user_id=item.user_id,
                full_name=item.full_name,
                current_workload=item.weighted_workload,
                max_workload=item.max_workload,
                routing_score=total_score,
                specialist_match=is_spec,
                eligible=can_take,
                excluded_reason=excluded_reason,
            )
        )
        if can_take:
            eligible_pool.append((item, is_spec, wl_score, bonus, total_score))

    if not eligible_pool:
        return RoutingSuggestionResponse(
            ticket_id=ticket.id,
            recommendation_status="NO_ELIGIBLE_AGENTS",
            max_workload=cfg.max_active_workload,
            ticket_priority_weight=prio_weight,
            effective_category=effective_category,
            manual_approval_required=True,
            reasons=[
                f"Không có AGENT đủ capacity cho ticket trọng số {prio_weight} (ngưỡng tối đa {cfg.max_active_workload})."
            ],
            candidates=candidates,
        )

    specialist_eligible = [c for c in eligible_pool if c[1]]
    selection_pool = specialist_eligible if specialist_eligible else eligible_pool
    # Deterministic selection: specialist preference -> lowest workload -> ascending user_id
    selection_pool.sort(key=lambda c: (0 if c[1] else 1, c[0].weighted_workload, str(c[0].user_id)))
    chosen, is_spec, wl_score, bonus, total_score = selection_pool[0]

    reasons = [
        f"Priority {ticket.priority} (trọng số {prio_weight}).",
        f"Workload hiện tại của {chosen.full_name}: {chosen.weighted_workload}/{chosen.max_workload}.",
    ]
    if effective_category:
        if is_spec:
            reasons.append(f"Khớp chuyên môn nhóm {effective_category} (+10 điểm ưu tiên).")
        elif spec_ids:
            reasons.append(
                f"Chuyên viên nhóm {effective_category} đã quá tải, fallback sang AGENT có workload thấp nhất."
            )
        else:
            reasons.append(f"Category {effective_category} chưa cấu hình specialist; chọn AGENT workload thấp nhất.")
    else:
        reasons.append("Ticket chưa phân loại category; chọn AGENT có workload thấp nhất.")

    if ticket.sentiment == "NEGATIVE" and ticket.priority in ("HIGH", "URGENT"):
        reasons.append("Cảnh báo: Sentiment NEGATIVE kết hợp priority cao, cần ưu tiên xem xét.")

    return RoutingSuggestionResponse(
        ticket_id=ticket.id,
        recommendation_status="RECOMMENDED",
        recommended_agent_id=chosen.user_id,
        recommended_agent_name=chosen.full_name,
        routing_score=total_score,
        workload_score=wl_score,
        specialist_bonus=bonus,
        current_workload=chosen.weighted_workload,
        max_workload=chosen.max_workload,
        ticket_priority_weight=prio_weight,
        effective_category=effective_category,
        specialist_match=is_spec,
        manual_approval_required=not cfg.auto_assign_enabled,
        reasons=reasons,
        candidates=candidates,
    )


def suggest_ticket_routing(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
) -> RoutingSuggestionResponse:
    ticket = db.scalar(
        select(Ticket).where(
            Ticket.id == ticket_id,
            Ticket.organization_id == membership.organization_id,
        )
    )
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    cfg = _get_or_init_routing_config(db, membership.organization_id)
    return _evaluate_routing_for_ticket(db, ticket, cfg)


def apply_routing_assignment(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
    payload: RoutingAssignRequest,
) -> RoutingAssignResponse:
    from app.services.ticket_service import get_ticket_detail

    stmt = select(Ticket).where(
        Ticket.id == ticket_id,
        Ticket.organization_id == membership.organization_id,
    )
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()

    ticket = db.scalar(stmt)
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

    if ticket.assigned_user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ticket already has an assignee.",
        )

    member_stmt = select(Membership).where(
        Membership.organization_id == membership.organization_id,
        Membership.user_id == payload.assigned_user_id,
    )
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        member_stmt = member_stmt.with_for_update()

    target_member = db.scalar(member_stmt)
    if target_member is None or target_member.role != "AGENT":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target assignee must be an AGENT member of this workspace.",
        )

    cfg = _get_or_init_routing_config(db, membership.organization_id)
    weights = cfg.priority_weights or DEFAULT_PRIORITY_WEIGHTS
    incoming_weight = int(weights.get(ticket.priority, 1))
    workloads = _compute_agent_workloads(
        db,
        membership.organization_id,
        cfg,
        only_user_id=payload.assigned_user_id,
    )
    if not workloads or (workloads[0].weighted_workload + incoming_weight) > workloads[0].max_workload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target agent does not have enough remaining workload capacity for this ticket.",
        )

    prev_assignee = ticket.assigned_user_id
    ticket.assigned_user_id = payload.assigned_user_id
    event = TicketEvent(
        organization_id=membership.organization_id,
        ticket_id=ticket.id,
        actor_user_id=membership.user_id,
        event_type="ASSIGNED",
        previous_value=str(prev_assignee) if prev_assignee else None,
        new_value=str(payload.assigned_user_id),
        metadata_json={
            "source": "MANUAL",
            "weighted_workload_before": workloads[0].weighted_workload,
            "max_workload": workloads[0].max_workload,
        },
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    return RoutingAssignResponse(
        ticket_id=ticket.id,
        previous_assignee_id=prev_assignee,
        new_assignee_id=payload.assigned_user_id,
        assignment_source="MANUAL",
        event_id=event.id,
        ticket=get_ticket_detail(db, membership.organization_id, ticket.id),
    )


def auto_assign_new_ticket(db: Session, ticket: Ticket, actor_user_id: UUID) -> None:
    """Auto-assign newly created unassigned ticket when workspace auto_assign_enabled is True."""
    if ticket.assigned_user_id is not None:
        return
    cfg = db.scalar(select(RoutingConfig).where(RoutingConfig.organization_id == ticket.organization_id))
    if cfg is None or not cfg.auto_assign_enabled:
        return

    suggestion = _evaluate_routing_for_ticket(db, ticket, cfg)
    if suggestion.recommendation_status != "RECOMMENDED" or suggestion.recommended_agent_id is None:
        return

    ticket.assigned_user_id = suggestion.recommended_agent_id
    db.add(
        TicketEvent(
            organization_id=ticket.organization_id,
            ticket_id=ticket.id,
            actor_user_id=actor_user_id,
            event_type="ASSIGNED",
            previous_value=None,
            new_value=str(suggestion.recommended_agent_id),
            metadata_json={
                "source": "AUTO",
                "routing_score": suggestion.routing_score,
                "reasons": suggestion.reasons,
            },
        )
    )
