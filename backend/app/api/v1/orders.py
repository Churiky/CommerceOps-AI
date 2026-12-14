from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.order import (
    OrderCreateRequest,
    OrderDetailResponse,
    OrderListResponse,
    OrderUpdateRequest,
)
from app.services.order_service import (
    create_order,
    get_order_detail,
    list_orders,
    update_order,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/orders", tags=["orders"])


@router.get("", response_model=OrderListResponse)
def list_orders_endpoint(
    workspace_id: UUID,
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    customer_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> OrderListResponse:
    return list_orders(
        db,
        membership.organization_id,
        search,
        status_filter,
        customer_id,
        date_from,
        date_to,
        sort_dir,
        page,
        page_size,
    )


@router.post("", response_model=OrderDetailResponse, status_code=status.HTTP_201_CREATED)
def create_order_endpoint(
    workspace_id: UUID,
    payload: OrderCreateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> OrderDetailResponse:
    return create_order(db, membership.organization_id, payload)


@router.get("/{order_id}", response_model=OrderDetailResponse)
def get_order_endpoint(
    workspace_id: UUID,
    order_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> OrderDetailResponse:
    return get_order_detail(db, membership.organization_id, order_id)


@router.patch("/{order_id}", response_model=OrderDetailResponse)
def update_order_endpoint(
    workspace_id: UUID,
    order_id: UUID,
    payload: OrderUpdateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> OrderDetailResponse:
    return update_order(db, membership.organization_id, order_id, payload)
