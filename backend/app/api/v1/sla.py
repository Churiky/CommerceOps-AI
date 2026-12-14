from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.sla import (
    SlaConfigResponse,
    SlaConfigUpdateRequest,
    SlaOverviewResponse,
    SlaStatusLiteral,
    TicketSlaItem,
    TicketSlaListResponse,
)
from app.services.sla_service import (
    get_sla_config,
    get_sla_overview,
    get_ticket_sla_detail,
    list_sla_tickets,
    update_sla_config,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/sla", tags=["sla"])


@router.get("/config", response_model=SlaConfigResponse)
def get_sla_config_endpoint(
    workspace_id: UUID,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> SlaConfigResponse:
    return get_sla_config(db, membership.organization_id)


@router.put("/config", response_model=SlaConfigResponse)
def update_sla_config_endpoint(
    workspace_id: UUID,
    payload: SlaConfigUpdateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN")),
    db: Session = Depends(get_db),
) -> SlaConfigResponse:
    return update_sla_config(db, membership, payload)


@router.get("/overview", response_model=SlaOverviewResponse)
def get_sla_overview_endpoint(
    workspace_id: UUID,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> SlaOverviewResponse:
    return get_sla_overview(db, membership.organization_id)


@router.get("/tickets", response_model=TicketSlaListResponse)
def list_sla_tickets_endpoint(
    workspace_id: UUID,
    priority: str | None = Query(default=None),
    assignee_id: UUID | None = Query(default=None),
    first_response_status: SlaStatusLiteral | None = Query(default=None),
    resolution_status: SlaStatusLiteral | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketSlaListResponse:
    return list_sla_tickets(
        db=db,
        membership=membership,
        priority=priority,
        assignee_id=assignee_id,
        first_response_status=first_response_status,
        resolution_status=resolution_status,
        page=page,
        page_size=page_size,
    )


@router.get("/tickets/{ticket_id}", response_model=TicketSlaItem)
def get_ticket_sla_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketSlaItem:
    return get_ticket_sla_detail(db=db, membership=membership, ticket_id=ticket_id)
