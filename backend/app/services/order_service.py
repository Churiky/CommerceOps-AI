from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.schemas.customer import CustomerResponse
from app.schemas.order import (
    OrderCreateRequest,
    OrderDetailResponse,
    OrderItemResponse,
    OrderListResponse,
    OrderResponse,
    OrderUpdateRequest,
)


def create_order(db: Session, organization_id: UUID, payload: OrderCreateRequest) -> OrderDetailResponse:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == payload.customer_id,
            Customer.organization_id == organization_id,
        )
    )
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found in this workspace.",
        )

    dup_order = db.scalar(
        select(Order).where(
            Order.organization_id == organization_id,
            Order.order_number == payload.order_number.strip(),
        )
    )
    if dup_order is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Order number already exists in this workspace.",
        )

    product_ids = list({item.product_id for item in payload.items})
    products = db.scalars(
        select(Product).where(
            Product.organization_id == organization_id,
            Product.id.in_(product_ids),
        )
    ).all()
    product_map = {p.id: p for p in products}

    if len(product_map) != len(product_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more products do not exist in this workspace.",
        )

    total_amount = Decimal("0.00")
    order_items: list[OrderItem] = []
    for item in payload.items:
        product = product_map[item.product_id]
        unit_price = item.unit_price if item.unit_price is not None else product.price
        subtotal = (unit_price * Decimal(item.quantity)).quantize(Decimal("0.01"))
        total_amount += subtotal
        order_items.append(
            OrderItem(
                organization_id=organization_id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=unit_price,
                subtotal=subtotal,
            )
        )

    order = Order(
        organization_id=organization_id,
        customer_id=customer.id,
        order_number=payload.order_number.strip(),
        status=payload.status,
        total_amount=total_amount,
        currency=payload.currency,
        order_date=payload.order_date or datetime.now(timezone.utc),
        external_id=payload.external_id,
        source=payload.source,
        items=order_items,
    )
    db.add(order)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Order creation conflict.")
    except Exception:
        db.rollback()
        raise

    return get_order_detail(db, organization_id, order.id)


def list_orders(
    db: Session,
    organization_id: UUID,
    search: str | None = None,
    status_filter: str | None = None,
    customer_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> OrderListResponse:
    stmt = (
        select(Order, Customer.full_name)
        .join(Customer, Customer.id == Order.customer_id)
        .where(Order.organization_id == organization_id)
    )
    count_stmt = select(func.count()).select_from(Order).where(Order.organization_id == organization_id)

    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Order.order_number.ilike(pattern))
        count_stmt = count_stmt.where(Order.order_number.ilike(pattern))
    if status_filter:
        stmt = stmt.where(Order.status == status_filter)
        count_stmt = count_stmt.where(Order.status == status_filter)
    if customer_id:
        stmt = stmt.where(Order.customer_id == customer_id)
        count_stmt = count_stmt.where(Order.customer_id == customer_id)
    if date_from:
        stmt = stmt.where(Order.order_date >= date_from)
        count_stmt = count_stmt.where(Order.order_date >= date_from)
    if date_to:
        stmt = stmt.where(Order.order_date <= date_to)
        count_stmt = count_stmt.where(Order.order_date <= date_to)

    stmt = stmt.order_by(Order.order_date.asc() if sort_dir == "asc" else Order.order_date.desc())
    total = db.scalar(count_stmt) or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()

    items = []
    for order, customer_name in rows:
        resp = OrderResponse.model_validate(order)
        resp.customer_name = customer_name
        items.append(resp)
    return OrderListResponse(items=items, total=total, page=page, page_size=page_size)


def get_order_detail(db: Session, organization_id: UUID, order_id: UUID) -> OrderDetailResponse:
    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.organization_id == organization_id)
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    customer = db.scalar(
        select(Customer).where(Customer.id == order.customer_id, Customer.organization_id == organization_id)
    )
    item_rows = db.execute(
        select(OrderItem, Product.name, Product.sku)
        .join(Product, Product.id == OrderItem.product_id)
        .where(OrderItem.order_id == order.id, OrderItem.organization_id == organization_id)
    ).all()

    resp = OrderDetailResponse.model_validate(order)
    resp.customer = CustomerResponse.model_validate(customer) if customer else None
    resp.customer_name = customer.full_name if customer else None
    resp.items = [
        OrderItemResponse(
            id=oi.id,
            order_id=oi.order_id,
            product_id=oi.product_id,
            product_name=p_name,
            product_sku=p_sku,
            quantity=oi.quantity,
            unit_price=oi.unit_price,
            subtotal=oi.subtotal,
        )
        for oi, p_name, p_sku in item_rows
    ]
    return resp


def update_order(
    db: Session, organization_id: UUID, order_id: UUID, payload: OrderUpdateRequest
) -> OrderDetailResponse:
    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.organization_id == organization_id)
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    if payload.status is not None:
        order.status = payload.status
    if payload.shipped_at is not None:
        order.shipped_at = payload.shipped_at
    if payload.delivered_at is not None:
        order.delivered_at = payload.delivered_at

    db.commit()
    return get_order_detail(db, organization_id, order.id)
