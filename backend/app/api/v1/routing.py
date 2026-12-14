from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.routing import (
    RoutingAssignRequest,
    RoutingAssignResponse,
    RoutingConfigResponse,
    RoutingConfigUpdateRequest,
    RoutingSuggestionResponse,
    WorkloadListResponse,
)
from app.services.routing_service import (
    apply_routing_assignment,
    get_routing_config,
    get_workload_summary,
    suggest_ticket_routing,
    update_routing_config,
)

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["routing"])


@router.get("/routing/config", response_model=RoutingConfigResponse)
def get_routing_config_endpoint(
    workspace_id: UUID,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> RoutingConfigResponse:
    return get_routing_config(db, membership.organization_id)


@router.put("/routing/config", response_model=RoutingConfigResponse)
def update_routing_config_endpoint(
    workspace_id: UUID,
    payload: RoutingConfigUpdateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN")),
    db: Session = Depends(get_db),
) -> RoutingConfigResponse:
    return update_routing_config(db, membership, payload)


@router.get("/routing/workload", response_model=WorkloadListResponse)
def get_routing_workload_endpoint(
    workspace_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> WorkloadListResponse:
    return get_workload_summary(db, membership)


@router.post("/tickets/{ticket_id}/routing/suggest", response_model=RoutingSuggestionResponse)
def suggest_ticket_routing_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> RoutingSuggestionResponse:
    return suggest_ticket_routing(db, membership, ticket_id)


@router.post("/tickets/{ticket_id}/routing/assign", response_model=RoutingAssignResponse)
def apply_ticket_routing_endpoint(
    workspace_id: UUID,
    ticket_id: UUID,
    payload: RoutingAssignRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> RoutingAssignResponse:
    return apply_routing_assignment(db, membership, ticket_id, payload)
