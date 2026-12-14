from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import (
    ProductCreateRequest,
    ProductListResponse,
    ProductResponse,
    ProductUpdateRequest,
)


def create_product(db: Session, organization_id: UUID, payload: ProductCreateRequest) -> Product:
    if payload.sku:
        dup = db.scalar(
            select(Product).where(
                Product.organization_id == organization_id,
                Product.sku == payload.sku.strip(),
            )
        )
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product SKU already exists in this workspace.",
            )

    product = Product(
        organization_id=organization_id,
        sku=payload.sku.strip() if payload.sku else None,
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category.strip() if payload.category else None,
        price=payload.price,
        currency=payload.currency,
        is_active=payload.is_active,
        external_id=payload.external_id,
        source=payload.source,
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate product SKU.")
    db.refresh(product)
    return product


def list_products(
    db: Session,
    organization_id: UUID,
    search: str | None = None,
    category: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20,
) -> ProductListResponse:
    stmt = select(Product).where(Product.organization_id == organization_id)
    count_stmt = select(func.count()).select_from(Product).where(Product.organization_id == organization_id)

    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(Product.name.ilike(pattern), Product.sku.ilike(pattern))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    if category:
        stmt = stmt.where(Product.category == category)
        count_stmt = count_stmt.where(Product.category == category)

    if is_active is not None:
        stmt = stmt.where(Product.is_active == is_active)
        count_stmt = count_stmt.where(Product.is_active == is_active)

    stmt = stmt.order_by(Product.created_at.desc())
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return ProductListResponse(
        items=[ProductResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_product(db: Session, organization_id: UUID, product_id: UUID) -> Product:
    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.organization_id == organization_id,
        )
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return product


def update_product(
    db: Session, organization_id: UUID, product_id: UUID, payload: ProductUpdateRequest
) -> Product:
    product = get_product(db, organization_id, product_id)
    if payload.sku and payload.sku.strip() != product.sku:
        dup = db.scalar(
            select(Product).where(
                Product.organization_id == organization_id,
                Product.sku == payload.sku.strip(),
                Product.id != product_id,
            )
        )
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product SKU already exists in this workspace.",
            )

    for field in ("sku", "name", "description", "category", "price", "currency", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            setattr(product, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(product)
    return product
