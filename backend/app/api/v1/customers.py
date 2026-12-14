from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.customer import (
    CustomerCreateRequest,
    CustomerListResponse,
    CustomerResponse,
    CustomerUpdateRequest,
)
from app.services.customer_service import (
    create_customer,
    get_customer,
    list_customers,
    update_customer,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/customers", tags=["customers"])


@router.get("", response_model=CustomerListResponse)
def list_customers_endpoint(
    workspace_id: UUID,
    search: str | None = None,
    source: str | None = None,
    sort_by: str = Query(default="created_at", pattern="^(created_at|full_name)$"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> CustomerListResponse:
    return list_customers(
        db, membership.organization_id, search, source, sort_by, sort_dir, page, page_size
    )


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer_endpoint(
    workspace_id: UUID,
    payload: CustomerCreateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = create_customer(db, membership.organization_id, payload)
    return CustomerResponse.model_validate(customer)


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer_endpoint(
    workspace_id: UUID,
    customer_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    return CustomerResponse.model_validate(get_customer(db, membership.organization_id, customer_id))


@router.patch("/{customer_id}", response_model=CustomerResponse)
def update_customer_endpoint(
    workspace_id: UUID,
    customer_id: UUID,
    payload: CustomerUpdateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = update_customer(db, membership.organization_id, customer_id, payload)
    return CustomerResponse.model_validate(customer)
