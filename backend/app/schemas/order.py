from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.customer import CustomerResponse

OrderStatusLiteral = Literal[
    "PENDING", "CONFIRMED", "PROCESSING", "SHIPPED", "DELIVERED", "CANCELLED", "RETURNED"
]


class OrderItemCreateRequest(BaseModel):
    product_id: UUID
    quantity: int = Field(gt=0)
    unit_price: Decimal | None = Field(default=None, ge=0)


class OrderCreateRequest(BaseModel):
    customer_id: UUID
    order_number: str = Field(min_length=1, max_length=100)
    status: OrderStatusLiteral = "PENDING"
    currency: str = Field(default="VND", min_length=3, max_length=3)
    order_date: datetime | None = None
    external_id: str | None = Field(default=None, max_length=120)
    source: str = Field(default="manual", max_length=50)
    items: list[OrderItemCreateRequest] = Field(min_length=1)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code.")
        return cleaned


class OrderUpdateRequest(BaseModel):
    status: OrderStatusLiteral | None = None
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    product_id: UUID
    product_name: str | None = None
    product_sku: str | None = None
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    customer_id: UUID
    customer_name: str | None = None
    order_number: str
    status: str
    total_amount: Decimal
    currency: str
    order_date: datetime
    shipped_at: datetime | None
    delivered_at: datetime | None
    external_id: str | None
    source: str
    created_at: datetime
    updated_at: datetime


class OrderDetailResponse(OrderResponse):
    customer: CustomerResponse | None = None
    items: list[OrderItemResponse] = []


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
