from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.ai_prediction import AiPrediction
from app.models.ai_suggestion import AiSuggestion
from app.models.customer import Customer
from app.models.membership import Membership
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_message import TicketMessage
from app.models.user import User
from app.schemas.analytics import (
    AgentPerformanceItem,
    AgentPerformanceResponse,
    AiBreakdownRow,
    AiPerformanceResponse,
    AiPredictionReviewStats,
    AiReviewTimeStats,
    AiSuggestionSummary,
    AnalyticsOverviewResponse,
    CustomerInsightsResponse,
    CustomerVolumeItem,
    DateRangeMeta,
    DistributionBucket,
    TicketDistributionResponse,
    TicketTrendPoint,
    TicketTrendsResponse,
)

MAX_RANGE_DAYS = 366


def _parse_bound(raw: str | None, is_end: bool) -> datetime | None:
    if not raw:
        return None
    text = raw.strip()
    try:
        if len(text) == 10:
            parsed_date = date.fromisoformat(text)
            dt = datetime(parsed_date.year, parsed_date.month, parsed_date.day, tzinfo=timezone.utc)
            return dt + timedelta(days=1) if is_end else dt
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid date format '{raw}'. Use YYYY-MM-DD or ISO-8601 UTC.",
        ) from exc


def resolve_date_range(
    preset: Literal["7d", "30d", "90d", "custom"] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> tuple[datetime, datetime, DateRangeMeta]:
    """Resolve consistent UTC [start_dt, end_exclusive_dt) bounds."""
    now = datetime.now(timezone.utc)
    if start_date or end_date:
        start_dt = _parse_bound(start_date, is_end=False)
        end_excl = _parse_bound(end_date, is_end=True)
        if start_dt is None and end_excl is not None:
            start_dt = end_excl - timedelta(days=30)
        elif end_excl is None and start_dt is not None:
            end_excl = now + timedelta(seconds=1)
        assert start_dt is not None and end_excl is not None
        if start_dt >= end_excl:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date must be before or equal to end_date.",
            )
        if (end_excl - start_dt).days > MAX_RANGE_DAYS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Date range cannot exceed {MAX_RANGE_DAYS} days.",
            )
        meta = DateRangeMeta(
            preset="custom",
            start_date=start_dt,
            end_date=end_excl - timedelta(microseconds=1),
        )
        return start_dt, end_excl, meta

    days_map = {"7d": 7, "30d": 30, "90d": 90}
    resolved_preset = preset if preset in days_map else "30d"
    days = days_map[resolved_preset]
    today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    end_excl = today_start + timedelta(days=1)
    start_dt = end_excl - timedelta(days=days)
    meta = DateRangeMeta(
        preset=resolved_preset,
        start_date=start_dt,
        end_date=end_excl - timedelta(microseconds=1),
    )
    return start_dt, end_excl, meta


def _dialect_name(db: Session) -> str:
    return db.bind.dialect.name if db.bind is not None else "postgresql"


def _sql_minutes_diff(dialect: str, start_col, end_col):
    if dialect == "postgresql":
        return func.extract("epoch", end_col - start_col) / 60.0
    return (func.julianday(end_col) - func.julianday(start_col)) * 1440.0


def _first_public_agent_reply_subquery(organization_id: UUID):
    """Earliest non-internal AGENT reply timestamp per ticket."""
    return (
        select(
            TicketMessage.ticket_id.label("ticket_id"),
            func.min(TicketMessage.created_at).label("first_reply_at"),
        )
        .where(
            TicketMessage.organization_id == organization_id,
            TicketMessage.sender_type == "AGENT",
            TicketMessage.is_internal.is_(False),
        )
        .group_by(TicketMessage.ticket_id)
        .subquery()
    )


def get_analytics_overview(
    db: Session,
    membership: Membership,
    start_dt: datetime,
    end_excl: datetime,
    meta: DateRangeMeta,
) -> AnalyticsOverviewResponse:
    org_id = membership.organization_id
    dialect = _dialect_name(db)
    base_filter = [
        Ticket.organization_id == org_id,
        Ticket.created_at >= start_dt,
        Ticket.created_at < end_excl,
    ]
    if membership.role == "AGENT":
        base_filter.append(Ticket.assigned_user_id == membership.user_id)

    row = db.execute(
        select(
            func.count(Ticket.id).label("total"),
            func.coalesce(func.sum(case((Ticket.status == "OPEN", 1), else_=0)), 0).label("open_cnt"),
            func.coalesce(func.sum(case((Ticket.status == "PENDING", 1), else_=0)), 0).label("pending_cnt"),
            func.coalesce(func.sum(case((Ticket.status == "IN_PROGRESS", 1), else_=0)), 0).label("in_progress_cnt"),
            func.coalesce(func.sum(case((Ticket.status == "RESOLVED", 1), else_=0)), 0).label("resolved_cnt"),
            func.coalesce(func.sum(case((Ticket.status == "CLOSED", 1), else_=0)), 0).label("closed_cnt"),
            func.coalesce(func.sum(case((Ticket.assigned_user_id.is_(None), 1), else_=0)), 0).label("unassigned_cnt"),
        ).where(*base_filter)
    ).one()

    total = int(row.total or 0)
    resolved_or_closed = int(row.resolved_cnt or 0) + int(row.closed_cnt or 0)

    backlog_filter = [
        Ticket.organization_id == org_id,
        Ticket.status.in_(["OPEN", "IN_PROGRESS", "PENDING"]),
    ]
    if membership.role == "AGENT":
        backlog_filter.append(Ticket.assigned_user_id == membership.user_id)
    current_backlog = int(db.scalar(select(func.count(Ticket.id)).where(*backlog_filter)) or 0)

    reopen_stmt = (
        select(func.count(func.distinct(TicketEvent.ticket_id)))
        .select_from(TicketEvent)
        .join(Ticket, Ticket.id == TicketEvent.ticket_id)
        .where(
            TicketEvent.organization_id == org_id,
            TicketEvent.event_type == "STATUS_CHANGED",
            TicketEvent.previous_value.in_(["RESOLVED", "CLOSED"]),
            TicketEvent.new_value.in_(["OPEN", "IN_PROGRESS", "PENDING"]),
            TicketEvent.created_at >= start_dt,
            TicketEvent.created_at < end_excl,
        )
    )
    if membership.role == "AGENT":
        reopen_stmt = reopen_stmt.where(Ticket.assigned_user_id == membership.user_id)
    reopened_tickets = int(db.scalar(reopen_stmt) or 0)

    first_reply_sq = _first_public_agent_reply_subquery(org_id)
    fr_diff_expr = _sql_minutes_diff(dialect, Ticket.created_at, first_reply_sq.c.first_reply_at)
    fr_row = db.execute(
        select(
            func.count(first_reply_sq.c.ticket_id).label("fr_count"),
            func.avg(fr_diff_expr).label("avg_fr"),
        )
        .select_from(Ticket)
        .join(first_reply_sq, first_reply_sq.c.ticket_id == Ticket.id)
        .where(*base_filter)
    ).one()
    fr_count = int(fr_row.fr_count or 0)
    avg_fr = round(float(fr_row.avg_fr), 2) if fr_row.avg_fr is not None else None

    res_diff_expr = _sql_minutes_diff(dialect, Ticket.created_at, Ticket.resolved_at)
    res_row = db.execute(
        select(
            func.count(Ticket.id).label("res_count"),
            func.avg(res_diff_expr).label("avg_res"),
        ).where(*base_filter, Ticket.resolved_at.is_not(None))
    ).one()
    res_count = int(res_row.res_count or 0)
    avg_res = round(float(res_row.avg_res), 2) if res_row.avg_res is not None else None

    median_res: float | None = None
    if res_count > 0:
        if dialect == "postgresql":
            val = db.scalar(
                select(func.percentile_cont(0.5).within_group(res_diff_expr)).where(
                    *base_filter, Ticket.resolved_at.is_not(None)
                )
            )
            median_res = round(float(val), 2) if val is not None else None
        else:
            ordered_diffs = db.scalars(
                select(res_diff_expr)
                .where(*base_filter, Ticket.resolved_at.is_not(None))
                .order_by(res_diff_expr.asc())
            ).all()
            mid = len(ordered_diffs) // 2
            if len(ordered_diffs) % 2 == 1:
                median_res = round(float(ordered_diffs[mid]), 2)
            else:
                median_res = round((float(ordered_diffs[mid - 1]) + float(ordered_diffs[mid])) / 2.0, 2)

    return AnalyticsOverviewResponse(
        date_range=meta,
        total_tickets=total,
        open_tickets=int(row.open_cnt or 0),
        pending_tickets=int(row.pending_cnt or 0),
        in_progress_tickets=int(row.in_progress_cnt or 0),
        resolved_tickets=int(row.resolved_cnt or 0),
        closed_tickets=int(row.closed_cnt or 0),
        reopened_tickets=reopened_tickets,
        unassigned_tickets=int(row.unassigned_cnt or 0),
        current_backlog_tickets=current_backlog,
        first_response_count=fr_count,
        first_response_rate=round((fr_count / total) * 100.0, 2) if total > 0 else 0.0,
        avg_first_response_minutes=avg_fr,
        resolved_with_timestamp_count=res_count,
        resolution_rate=round((resolved_or_closed / total) * 100.0, 2) if total > 0 else 0.0,
        avg_resolution_minutes=avg_res,
        median_resolution_minutes=median_res,
    )


def _bucket_expr(dialect: str, col, group_by: Literal["day", "week"]):
    if dialect == "postgresql":
        unit = "week" if group_by == "week" else "day"
        return func.to_char(func.date_trunc(unit, col), "YYYY-MM-DD")
    if group_by == "week":
        return func.strftime("%Y-W%W", col)
    return func.strftime("%Y-%m-%d", col)


def get_ticket_trends(
    db: Session,
    membership: Membership,
    start_dt: datetime,
    end_excl: datetime,
    meta: DateRangeMeta,
    group_by: Literal["day", "week"] = "day",
) -> TicketTrendsResponse:
    org_id = membership.organization_id
    dialect = _dialect_name(db)

    created_bucket = _bucket_expr(dialect, Ticket.created_at, group_by).label("bucket")
    created_stmt = select(created_bucket, func.count(Ticket.id).label("cnt")).where(
        Ticket.organization_id == org_id,
        Ticket.created_at >= start_dt,
        Ticket.created_at < end_excl,
    )
    if membership.role == "AGENT":
        created_stmt = created_stmt.where(Ticket.assigned_user_id == membership.user_id)
    created_rows = db.execute(created_stmt.group_by(created_bucket)).all()

    resolved_bucket = _bucket_expr(dialect, Ticket.resolved_at, group_by).label("bucket")
    resolved_stmt = select(resolved_bucket, func.count(Ticket.id).label("cnt")).where(
        Ticket.organization_id == org_id,
        Ticket.resolved_at.is_not(None),
        Ticket.resolved_at >= start_dt,
        Ticket.resolved_at < end_excl,
    )
    if membership.role == "AGENT":
        resolved_stmt = resolved_stmt.where(Ticket.assigned_user_id == membership.user_id)
    resolved_rows = db.execute(resolved_stmt.group_by(resolved_bucket)).all()

    created_map = {str(r.bucket): int(r.cnt) for r in created_rows if r.bucket is not None}
    resolved_map = {str(r.bucket): int(r.cnt) for r in resolved_rows if r.bucket is not None}

    series: list[TicketTrendPoint] = []
    if group_by == "day":
        cursor = start_dt
        while cursor < end_excl:
            key = cursor.strftime("%Y-%m-%d")
            series.append(
                TicketTrendPoint(
                    bucket=key,
                    created_count=created_map.get(key, 0),
                    resolved_count=resolved_map.get(key, 0),
                )
            )
            cursor += timedelta(days=1)
    else:
        all_keys = sorted(set(created_map.keys()) | set(resolved_map.keys()))
        for key in all_keys:
            series.append(
                TicketTrendPoint(
                    bucket=key,
                    created_count=created_map.get(key, 0),
                    resolved_count=resolved_map.get(key, 0),
                )
            )

    return TicketTrendsResponse(date_range=meta, group_by=group_by, series=series)


def _group_distribution(
    db: Session,
    col,
    fallback: str,
    filters: list,
    total: int,
) -> list[DistributionBucket]:
    expr = func.coalesce(col, fallback).label("label")
    rows = db.execute(
        select(expr, func.count(Ticket.id).label("cnt"))
        .where(*filters)
        .group_by(expr)
        .order_by(func.count(Ticket.id).desc())
    ).all()
    return [
        DistributionBucket(
            label=str(r.label),
            count=int(r.cnt),
            percentage=round((int(r.cnt) / total) * 100.0, 2) if total > 0 else 0.0,
        )
        for r in rows
    ]


def get_ticket_distribution(
    db: Session,
    membership: Membership,
    start_dt: datetime,
    end_excl: datetime,
    meta: DateRangeMeta,
) -> TicketDistributionResponse:
    filters = [
        Ticket.organization_id == membership.organization_id,
        Ticket.created_at >= start_dt,
        Ticket.created_at < end_excl,
    ]
    if membership.role == "AGENT":
        filters.append(Ticket.assigned_user_id == membership.user_id)

    total = int(db.scalar(select(func.count(Ticket.id)).where(*filters)) or 0)
    return TicketDistributionResponse(
        date_range=meta,
        total_tickets=total,
        by_status=_group_distribution(db, Ticket.status, "UNKNOWN", filters, total),
        by_priority=_group_distribution(db, Ticket.priority, "UNKNOWN", filters, total),
        by_category=_group_distribution(db, Ticket.category, "UNCLASSIFIED", filters, total),
        by_sentiment=_group_distribution(db, Ticket.sentiment, "UNANALYZED", filters, total),
    )


def get_agent_performance(
    db: Session,
    membership: Membership,
    start_dt: datetime,
    end_excl: datetime,
    meta: DateRangeMeta,
) -> AgentPerformanceResponse:
    org_id = membership.organization_id
    dialect = _dialect_name(db)
    is_own_scope = membership.role == "AGENT"

    member_stmt = (
        select(Membership.user_id, Membership.role, User.full_name)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == org_id)
        .order_by(User.full_name.asc())
    )
    if is_own_scope:
        member_stmt = member_stmt.where(Membership.user_id == membership.user_id)
    members = db.execute(member_stmt).all()

    unassigned_in_range = int(
        db.scalar(
            select(func.count(Ticket.id)).where(
                Ticket.organization_id == org_id,
                Ticket.created_at >= start_dt,
                Ticket.created_at < end_excl,
                Ticket.assigned_user_id.is_(None),
            )
        )
        or 0
    )

    # 1. Assigned tickets created in range
    assigned_rows = db.execute(
        select(
            Ticket.assigned_user_id.label("uid"),
            func.count(Ticket.id).label("cnt"),
        )
        .where(
            Ticket.organization_id == org_id,
            Ticket.created_at >= start_dt,
            Ticket.created_at < end_excl,
            Ticket.assigned_user_id.is_not(None),
        )
        .group_by(Ticket.assigned_user_id)
    ).all()
    assigned_map = {r.uid: int(r.cnt) for r in assigned_rows}

    # 2. Resolved tickets assigned to agent (by resolved_at in range)
    res_diff = _sql_minutes_diff(dialect, Ticket.created_at, Ticket.resolved_at)
    resolved_rows = db.execute(
        select(
            Ticket.assigned_user_id.label("uid"),
            func.count(Ticket.id).label("cnt"),
            func.avg(res_diff).label("avg_res"),
        )
        .where(
            Ticket.organization_id == org_id,
            Ticket.resolved_at.is_not(None),
            Ticket.resolved_at >= start_dt,
            Ticket.resolved_at < end_excl,
            Ticket.assigned_user_id.is_not(None),
        )
        .group_by(Ticket.assigned_user_id)
    ).all()
    resolved_map = {
        r.uid: (int(r.cnt), round(float(r.avg_res), 2) if r.avg_res is not None else None)
        for r in resolved_rows
    }

    # 3. Active assigned workload right now
    active_rows = db.execute(
        select(
            Ticket.assigned_user_id.label("uid"),
            func.count(Ticket.id).label("cnt"),
        )
        .where(
            Ticket.organization_id == org_id,
            Ticket.status.in_(["OPEN", "IN_PROGRESS", "PENDING"]),
            Ticket.assigned_user_id.is_not(None),
        )
        .group_by(Ticket.assigned_user_id)
    ).all()
    active_map = {r.uid: int(r.cnt) for r in active_rows}

    # 4. First public AGENT responder attribution (distinct from assignee!)
    first_reply_sq = _first_public_agent_reply_subquery(org_id)
    fr_diff = _sql_minutes_diff(dialect, Ticket.created_at, first_reply_sq.c.first_reply_at)
    fr_rows = db.execute(
        select(
            TicketMessage.sender_user_id.label("uid"),
            func.count(func.distinct(Ticket.id)).label("cnt"),
            func.avg(fr_diff).label("avg_fr"),
        )
        .select_from(Ticket)
        .join(first_reply_sq, first_reply_sq.c.ticket_id == Ticket.id)
        .join(
            TicketMessage,
            (TicketMessage.ticket_id == Ticket.id)
            & (TicketMessage.created_at == first_reply_sq.c.first_reply_at)
            & (TicketMessage.sender_type == "AGENT")
            & (TicketMessage.is_internal.is_(False)),
        )
        .where(
            Ticket.organization_id == org_id,
            Ticket.created_at >= start_dt,
            Ticket.created_at < end_excl,
            TicketMessage.sender_user_id.is_not(None),
        )
        .group_by(TicketMessage.sender_user_id)
    ).all()
    fr_map = {
        r.uid: (int(r.cnt), round(float(r.avg_fr), 2) if r.avg_fr is not None else None)
        for r in fr_rows
    }

    items: list[AgentPerformanceItem] = []
    for uid, role, full_name in members:
        res_cnt, avg_res = resolved_map.get(uid, (0, None))
        fr_cnt, avg_fr = fr_map.get(uid, (0, None))
        items.append(
            AgentPerformanceItem(
                user_id=uid,
                full_name=full_name,
                role=role,
                assigned_tickets=assigned_map.get(uid, 0),
                resolved_assigned_tickets=res_cnt,
                avg_resolution_minutes_assigned=avg_res,
                first_responded_tickets=fr_cnt,
                avg_first_response_minutes=avg_fr,
                active_assigned_tickets=active_map.get(uid, 0),
            )
        )

    return AgentPerformanceResponse(
        date_range=meta,
        scope="OWN" if is_own_scope else "ALL",
        unassigned_tickets_in_range=0 if is_own_scope else unassigned_in_range,
        agents=items,
    )


def get_customer_insights(
    db: Session,
    organization_id: UUID,
    start_dt: datetime,
    end_excl: datetime,
    meta: DateRangeMeta,
) -> CustomerInsightsResponse:
    per_customer_sq = (
        select(
            Ticket.customer_id.label("customer_id"),
            func.count(Ticket.id).label("ticket_cnt"),
            func.coalesce(
                func.sum(case((Ticket.status.in_(["OPEN", "IN_PROGRESS", "PENDING"]), 1), else_=0)),
                0,
            ).label("open_cnt"),
        )
        .where(
            Ticket.organization_id == organization_id,
            Ticket.created_at >= start_dt,
            Ticket.created_at < end_excl,
        )
        .group_by(Ticket.customer_id)
        .subquery()
    )

    agg = db.execute(
        select(
            func.count(per_customer_sq.c.customer_id).label("active_customers"),
            func.coalesce(func.sum(case((per_customer_sq.c.ticket_cnt >= 2, 1), else_=0)), 0).label(
                "repeat_customers"
            ),
        )
    ).one()

    total_active = int(agg.active_customers or 0)
    repeat_cnt = int(agg.repeat_customers or 0)
    repeat_rate = round((repeat_cnt / total_active) * 100.0, 2) if total_active > 0 else 0.0

    top_rows = db.execute(
        select(
            Customer.id,
            Customer.full_name,
            per_customer_sq.c.ticket_cnt,
            per_customer_sq.c.open_cnt,
        )
        .join(per_customer_sq, per_customer_sq.c.customer_id == Customer.id)
        .where(Customer.organization_id == organization_id)
        .order_by(per_customer_sq.c.ticket_cnt.desc(), Customer.full_name.asc())
        .limit(10)
    ).all()

    return CustomerInsightsResponse(
        date_range=meta,
        total_active_customers=total_active,
        repeat_customers=repeat_cnt,
        repeat_contact_rate=repeat_rate,
        top_customers=[
            CustomerVolumeItem(
                customer_id=r.id,
                full_name=r.full_name,
                ticket_count=int(r.ticket_cnt),
                open_tickets_count=int(r.open_cnt),
            )
            for r in top_rows
        ],
    )


def _pct(num: int, den: int) -> float | None:
    if den <= 0:
        return None
    return round((num / den) * 100.0, 2)


def _suggestion_agg_columns():
    return (
        func.count(AiSuggestion.id).label("total"),
        func.coalesce(func.sum(case((AiSuggestion.status == "GENERATED", 1), else_=0)), 0).label("pending"),
        func.coalesce(func.sum(case((AiSuggestion.status == "ACCEPTED", 1), else_=0)), 0).label("accepted"),
        func.coalesce(func.sum(case((AiSuggestion.status == "EDITED", 1), else_=0)), 0).label("edited"),
        func.coalesce(func.sum(case((AiSuggestion.status == "REJECTED", 1), else_=0)), 0).label("rejected"),
        func.coalesce(func.sum(case((AiSuggestion.status == "NO_RELEVANT_CONTEXT", 1), else_=0)), 0).label("no_ctx"),
    )


def _build_breakdown_row(label: str, row) -> AiBreakdownRow:
    total = int(row.total or 0)
    pending = int(row.pending or 0)
    accepted = int(row.accepted or 0)
    edited = int(row.edited or 0)
    rejected = int(row.rejected or 0)
    no_ctx = int(row.no_ctx or 0)
    reviewed = accepted + edited + rejected
    actionable = reviewed + pending
    return AiBreakdownRow(
        label=label,
        total_suggestions=total,
        actionable_suggestions=actionable,
        reviewed=reviewed,
        pending=pending,
        accepted=accepted,
        edited=edited,
        rejected=rejected,
        no_relevant_context=no_ctx,
        review_rate=_pct(reviewed, actionable),
        acceptance_rate=_pct(accepted, reviewed),
        edit_rate=_pct(edited, reviewed),
        rejection_rate=_pct(rejected, reviewed),
        sample_size=reviewed,
    )


def get_ai_performance(
    db: Session,
    membership: Membership,
    start_dt: datetime,
    end_excl: datetime,
    meta: DateRangeMeta,
) -> AiPerformanceResponse:
    org_id = membership.organization_id
    dialect = _dialect_name(db)
    is_own = membership.role == "AGENT"

    sug_filters = [
        AiSuggestion.organization_id == org_id,
        AiSuggestion.created_at >= start_dt,
        AiSuggestion.created_at < end_excl,
    ]
    if is_own:
        sug_filters.append(Ticket.assigned_user_id == membership.user_id)

    # 1. Summary (1-to-N join with Ticket, no fan-out)
    sum_row = db.execute(
        select(*_suggestion_agg_columns())
        .select_from(AiSuggestion)
        .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
        .where(*sug_filters)
    ).one()
    s_total = int(sum_row.total or 0)
    s_pending = int(sum_row.pending or 0)
    s_accepted = int(sum_row.accepted or 0)
    s_edited = int(sum_row.edited or 0)
    s_rejected = int(sum_row.rejected or 0)
    s_no_ctx = int(sum_row.no_ctx or 0)
    s_reviewed = s_accepted + s_edited + s_rejected
    s_actionable = s_reviewed + s_pending

    summary = AiSuggestionSummary(
        total_suggestions=s_total,
        actionable_suggestions=s_actionable,
        reviewed_suggestions=s_reviewed,
        pending_suggestions=s_pending,
        accepted_suggestions=s_accepted,
        edited_suggestions=s_edited,
        rejected_suggestions=s_rejected,
        no_relevant_context_count=s_no_ctx,
        review_rate=_pct(s_reviewed, s_actionable),
        acceptance_rate=_pct(s_accepted, s_reviewed),
        edit_rate=_pct(s_edited, s_reviewed),
        rejection_rate=_pct(s_rejected, s_reviewed),
    )

    # 2. Category breakdown (current ticket.category)
    cat_expr = func.coalesce(Ticket.category, "UNCLASSIFIED").label("lbl")
    cat_rows = db.execute(
        select(cat_expr, *_suggestion_agg_columns())
        .select_from(AiSuggestion)
        .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
        .where(*sug_filters)
        .group_by(cat_expr)
        .order_by(func.count(AiSuggestion.id).desc())
    ).all()
    by_category = [_build_breakdown_row(str(r.lbl), r) for r in cat_rows]

    # 3. Sentiment breakdown (current ticket.sentiment)
    sent_expr = func.coalesce(Ticket.sentiment, "UNANALYZED").label("lbl")
    sent_rows = db.execute(
        select(sent_expr, *_suggestion_agg_columns())
        .select_from(AiSuggestion)
        .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
        .where(*sug_filters)
        .group_by(sent_expr)
        .order_by(func.count(AiSuggestion.id).desc())
    ).all()
    by_sentiment = [_build_breakdown_row(str(r.lbl), r) for r in sent_rows]

    # 4. Prediction review coverage (separate query on AiPrediction, no join with AiSuggestion)
    pred_filters = [
        AiPrediction.organization_id == org_id,
        AiPrediction.created_at >= start_dt,
        AiPrediction.created_at < end_excl,
    ]
    if is_own:
        pred_filters.append(Ticket.assigned_user_id == membership.user_id)

    pred_row = db.execute(
        select(
            func.count(AiPrediction.id).label("total"),
            func.coalesce(
                func.sum(case((AiPrediction.prediction_type == "CLASSIFICATION", 1), else_=0)), 0
            ).label("cls_total"),
            func.coalesce(
                func.sum(case((AiPrediction.prediction_type == "SENTIMENT", 1), else_=0)), 0
            ).label("sent_total"),
            func.coalesce(
                func.sum(case((AiPrediction.manual_reviewed.is_(True), 1), else_=0)), 0
            ).label("reviewed_total"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (AiPrediction.prediction_type == "CLASSIFICATION")
                            & (AiPrediction.manual_reviewed.is_(True)),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("cls_reviewed"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            (AiPrediction.prediction_type == "SENTIMENT")
                            & (AiPrediction.manual_reviewed.is_(True)),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("sent_reviewed"),
        )
        .select_from(AiPrediction)
        .join(Ticket, Ticket.id == AiPrediction.ticket_id)
        .where(*pred_filters)
    ).one()

    p_total = int(pred_row.total or 0)
    p_cls_total = int(pred_row.cls_total or 0)
    p_sent_total = int(pred_row.sent_total or 0)
    p_reviewed = int(pred_row.reviewed_total or 0)
    p_cls_rev = int(pred_row.cls_reviewed or 0)
    p_sent_rev = int(pred_row.sent_reviewed or 0)

    prediction_review = AiPredictionReviewStats(
        total_predictions=p_total,
        total_classification_predictions=p_cls_total,
        total_sentiment_predictions=p_sent_total,
        manually_reviewed_predictions=p_reviewed,
        pending_review_predictions=max(0, p_total - p_reviewed),
        manual_review_coverage=_pct(p_reviewed, p_total),
        classification_reviewed_count=p_cls_rev,
        classification_review_coverage=_pct(p_cls_rev, p_cls_total),
        sentiment_reviewed_count=p_sent_rev,
        sentiment_review_coverage=_pct(p_sent_rev, p_sent_total),
    )

    # 5. Review time (only valid non-negative approved_at - created_at for ACCEPTED/EDITED/REJECTED)
    rt_filters = [
        *sug_filters,
        AiSuggestion.status.in_(["ACCEPTED", "EDITED", "REJECTED"]),
        AiSuggestion.approved_at.is_not(None),
        AiSuggestion.approved_at >= AiSuggestion.created_at,
    ]
    rt_diff = _sql_minutes_diff(dialect, AiSuggestion.created_at, AiSuggestion.approved_at)
    rt_row = db.execute(
        select(
            func.count(AiSuggestion.id).label("cnt"),
            func.avg(rt_diff).label("avg_m"),
        )
        .select_from(AiSuggestion)
        .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
        .where(*rt_filters)
    ).one()
    rt_cnt = int(rt_row.cnt or 0)
    rt_avg = round(float(rt_row.avg_m), 2) if rt_row.avg_m is not None else None

    rt_median: float | None = None
    if rt_cnt > 0:
        if dialect == "postgresql":
            med_val = db.scalar(
                select(func.percentile_cont(0.5).within_group(rt_diff))
                .select_from(AiSuggestion)
                .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
                .where(*rt_filters)
            )
            rt_median = round(float(med_val), 2) if med_val is not None else None
        else:
            diffs = db.scalars(
                select(rt_diff)
                .select_from(AiSuggestion)
                .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
                .where(*rt_filters)
                .order_by(rt_diff.asc())
            ).all()
            mid = len(diffs) // 2
            rt_median = (
                round(float(diffs[mid]), 2)
                if len(diffs) % 2 == 1
                else round((float(diffs[mid - 1]) + float(diffs[mid])) / 2.0, 2)
            )

    outcome_rows = db.execute(
        select(AiSuggestion.status, func.avg(rt_diff).label("avg_m"))
        .select_from(AiSuggestion)
        .join(Ticket, Ticket.id == AiSuggestion.ticket_id)
        .where(*rt_filters)
        .group_by(AiSuggestion.status)
    ).all()
    by_outcome: dict[str, float | None] = {"ACCEPTED": None, "EDITED": None, "REJECTED": None}
    for st, avg_m in outcome_rows:
        if st in by_outcome and avg_m is not None:
            by_outcome[st] = round(float(avg_m), 2)

    return AiPerformanceResponse(
        date_range=meta,
        scope="OWN" if is_own else "ALL",
        summary=summary,
        by_category=by_category,
        by_sentiment=by_sentiment,
        prediction_review=prediction_review,
        review_time=AiReviewTimeStats(
            reviewed_with_valid_timestamp_count=rt_cnt,
            avg_review_minutes=rt_avg,
            median_review_minutes=rt_median,
            by_outcome=by_outcome,
        ),
        metric_definition=(
            "Created-cohort outcome: lọc theo AiSuggestion.created_at trong khoảng thời gian; "
            "Actionable = Accepted + Edited + Rejected + Pending (không tính NO_RELEVANT_CONTEXT); "
            "Acceptance/Edit/Rejection Rate tính trên mẫu số Reviewed."
        ),
        limitations=[
            "Acceptance Rate phản ánh mức độ nhân viên chấp nhận gợi ý RAG, không phải độ chính xác (AI Accuracy).",
            "Manual Review Coverage phản ánh tỷ lệ bản ghi AiPrediction đã được đánh dấu manual_reviewed, không phải độ chính xác mô hình ML.",
            "Category & Sentiment breakdown sử dụng metadata hiện tại trên Ticket (AiSuggestion không lưu snapshot lúc tạo).",
        ],
    )
