from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.analytics import (
    AgentPerformanceResponse,
    AiPerformanceResponse,
    AnalyticsOverviewResponse,
    CustomerInsightsResponse,
    TicketDistributionResponse,
    TicketTrendsResponse,
)
from app.services.analytics_service import (
    get_agent_performance,
    get_ai_performance,
    get_analytics_overview,
    get_customer_insights,
    get_ticket_distribution,
    get_ticket_trends,
    resolve_date_range,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview_endpoint(
    workspace_id: UUID,
    preset: Literal["7d", "30d", "90d", "custom"] | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    start_dt, end_excl, meta = resolve_date_range(preset=preset, start_date=start_date, end_date=end_date)
    return get_analytics_overview(db, membership, start_dt, end_excl, meta)


@router.get("/tickets/trends", response_model=TicketTrendsResponse)
def analytics_ticket_trends_endpoint(
    workspace_id: UUID,
    preset: Literal["7d", "30d", "90d", "custom"] | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    group_by: Literal["day", "week"] = Query(default="day"),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketTrendsResponse:
    start_dt, end_excl, meta = resolve_date_range(preset=preset, start_date=start_date, end_date=end_date)
    return get_ticket_trends(db, membership, start_dt, end_excl, meta, group_by=group_by)


@router.get("/tickets/distribution", response_model=TicketDistributionResponse)
def analytics_ticket_distribution_endpoint(
    workspace_id: UUID,
    preset: Literal["7d", "30d", "90d", "custom"] | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketDistributionResponse:
    start_dt, end_excl, meta = resolve_date_range(preset=preset, start_date=start_date, end_date=end_date)
    return get_ticket_distribution(db, membership, start_dt, end_excl, meta)


@router.get("/agents/performance", response_model=AgentPerformanceResponse)
def analytics_agent_performance_endpoint(
    workspace_id: UUID,
    preset: Literal["7d", "30d", "90d", "custom"] | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AgentPerformanceResponse:
    start_dt, end_excl, meta = resolve_date_range(preset=preset, start_date=start_date, end_date=end_date)
    return get_agent_performance(db, membership, start_dt, end_excl, meta)


@router.get("/customers/insights", response_model=CustomerInsightsResponse)
def analytics_customer_insights_endpoint(
    workspace_id: UUID,
    preset: Literal["7d", "30d", "90d", "custom"] | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> CustomerInsightsResponse:
    start_dt, end_excl, meta = resolve_date_range(preset=preset, start_date=start_date, end_date=end_date)
    return get_customer_insights(db, membership.organization_id, start_dt, end_excl, meta)


@router.get("/ai/performance", response_model=AiPerformanceResponse)
def analytics_ai_performance_endpoint(
    workspace_id: UUID,
    preset: Literal["7d", "30d", "90d", "custom"] | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> AiPerformanceResponse:
    start_dt, end_excl, meta = resolve_date_range(preset=preset, start_date=start_date, end_date=end_date)
    return get_ai_performance(db, membership, start_dt, end_excl, meta)
