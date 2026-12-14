from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.ticket import (
    TicketAssignRequest,
    TicketCreateRequest,
    TicketDetailResponse,
    TicketEventResponse,
    TicketListResponse,
    TicketMessageCreateRequest,
    TicketMessageResponse,
    TicketUpdateRequest,
)
from app.services.ticket_service import (
    add_ticket_message,
    assign_ticket,
    create_ticket,
    get_ticket_detail,
    list_ticket_events,
    list_ticket_messages,
    list_tickets,
    update_ticket,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/tickets", tags=["tickets"])


@router.get("", response_model=TicketListResponse)
def list_tickets_endpoint(
    workspace_id: UUID,
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    priority_filter: str | None = Query(default=None, alias="priority"),
    category_filter: str | None = Query(default=None, alias="category"),
    unassigned: bool = Query(default=False),
    assigned_to_me: bool = Query(default=False),
    sla_status: Literal["AT_RISK", "BREACHED"] | None = Query(default=None),
    assigned_user_id: UUID | None = None,
    customer_id: UUID | None = None,
    sort_by: str = Query(default="created_at", pattern="^(created_at|updated_at)$"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketListResponse:
    effective_assignee = membership.user_id if assigned_to_me else assigned_user_id
    return list_tickets(
        db,
        membership.organization_id,
        search,
        status_filter,
        priority_filter,
        effective_assignee,
        customer_id,
        sort_by,
        sort_dir,
        page,
        page_size,
        unassigned=unassigned,
        category_filter=category_filter,
        sla_status=sla_status,
    )


@router.post("", response_model=TicketDetailResponse, status_code=status.HTTP_201_CREATED)
def create_ticket_endpoint(
    workspace_id: UUID,
    payload: TicketCreateRequest,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return create_ticket(db, membership.organization_id, membership.user_id, payload)


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
def get_ticket_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return get_ticket_detail(db, membership.organization_id, ticket_id)


@router.patch("/{ticket_id}", response_model=TicketDetailResponse)
def update_ticket_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    payload: TicketUpdateRequest,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return update_ticket(db, membership, ticket_id, payload)


@router.post("/{ticket_id}/assign", response_model=TicketDetailResponse)
def assign_ticket_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    payload: TicketAssignRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> TicketDetailResponse:
    return assign_ticket(db, membership, ticket_id, payload)


@router.get("/{ticket_id}/messages", response_model=list[TicketMessageResponse])
def list_ticket_messages_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> list[TicketMessageResponse]:
    return list_ticket_messages(db, membership.organization_id, ticket_id)


@router.post(
    "/{ticket_id}/messages",
    response_model=TicketMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_ticket_message_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    payload: TicketMessageCreateRequest,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> TicketMessageResponse:
    return add_ticket_message(db, membership, ticket_id, payload)


@router.get("/{ticket_id}/events", response_model=list[TicketEventResponse])
def list_ticket_events_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> list[TicketEventResponse]:
    return list_ticket_events(db, membership.organization_id, ticket_id)
