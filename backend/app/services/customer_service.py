from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.schemas.customer import (
    CustomerCreateRequest,
    CustomerListResponse,
    CustomerResponse,
    CustomerUpdateRequest,
)


def create_customer(db: Session, organization_id: UUID, payload: CustomerCreateRequest) -> Customer:
    if payload.email:
        dup_email = db.scalar(
            select(Customer).where(
                Customer.organization_id == organization_id,
                Customer.email == payload.email,
            )
        )
        if dup_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Customer with this email already exists in this workspace.",
            )
    if payload.external_id:
        dup_ext = db.scalar(
            select(Customer).where(
                Customer.organization_id == organization_id,
                Customer.external_id == payload.external_id,
            )
        )
        if dup_ext is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Customer with this external_id already exists in this workspace.",
            )

    customer = Customer(
        organization_id=organization_id,
        customer_code=payload.customer_code,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        address=payload.address,
        city=payload.city,
        country=payload.country,
        external_id=payload.external_id,
        source=payload.source,
    )
    db.add(customer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate customer record.")
    db.refresh(customer)
    return customer


def list_customers(
    db: Session,
    organization_id: UUID,
    search: str | None = None,
    source: str | None = None,
    sort_by: str = "created_at",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> CustomerListResponse:
    stmt = select(Customer).where(Customer.organization_id == organization_id)
    count_stmt = select(func.count()).select_from(Customer).where(Customer.organization_id == organization_id)

    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(
            Customer.full_name.ilike(pattern),
            Customer.email.ilike(pattern),
            Customer.phone.ilike(pattern),
            Customer.customer_code.ilike(pattern),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    if source:
        stmt = stmt.where(Customer.source == source)
        count_stmt = count_stmt.where(Customer.source == source)

    sort_col = Customer.full_name if sort_by == "full_name" else Customer.created_at
    stmt = stmt.order_by(sort_col.asc() if sort_dir == "asc" else sort_col.desc())

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return CustomerListResponse(
        items=[CustomerResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_customer(db: Session, organization_id: UUID, customer_id: UUID) -> Customer:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == customer_id,
            Customer.organization_id == organization_id,
        )
    )
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
    return customer


def update_customer(
    db: Session, organization_id: UUID, customer_id: UUID, payload: CustomerUpdateRequest
) -> Customer:
    customer = get_customer(db, organization_id, customer_id)
    if payload.email and payload.email != customer.email:
        dup_email = db.scalar(
            select(Customer).where(
                Customer.organization_id == organization_id,
                Customer.email == payload.email,
                Customer.id != customer_id,
            )
        )
        if dup_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Customer with this email already exists in this workspace.",
            )

    for field in ("customer_code", "full_name", "email", "phone", "address", "city", "country"):
        val = getattr(payload, field)
        if val is not None:
            setattr(customer, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(customer)
    return customer
