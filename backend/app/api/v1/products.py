from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_workspace_membership, require_workspace_role
from app.models.membership import Membership
from app.schemas.product import (
    ProductCreateRequest,
    ProductListResponse,
    ProductResponse,
    ProductUpdateRequest,
)
from app.services.product_service import (
    create_product,
    get_product,
    list_products,
    update_product,
)

router = APIRouter(prefix="/workspaces/{workspace_id}/products", tags=["products"])


@router.get("", response_model=ProductListResponse)
def list_products_endpoint(
    workspace_id: UUID,
    search: str | None = None,
    category: str | None = None,
    is_active: bool | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> ProductListResponse:
    return list_products(db, membership.organization_id, search, category, is_active, page, page_size)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product_endpoint(
    workspace_id: UUID,
    payload: ProductCreateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = create_product(db, membership.organization_id, payload)
    return ProductResponse.model_validate(product)


@router.get("/{product_id}", response_model=ProductResponse)
def get_product_endpoint(
    workspace_id: UUID,
    product_id: UUID,
    membership: Membership = Depends(get_workspace_membership),
    db: Session = Depends(get_db),
) -> ProductResponse:
    return ProductResponse.model_validate(get_product(db, membership.organization_id, product_id))


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product_endpoint(
    workspace_id: UUID,
    product_id: UUID,
    payload: ProductUpdateRequest,
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = update_product(db, membership.organization_id, product_id, payload)
    return ProductResponse.model_validate(product)
