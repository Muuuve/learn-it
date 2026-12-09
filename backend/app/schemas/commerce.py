from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import OrderStatus, PaymentStatus
from app.schemas.catalog import CourseListItem


class CartItemOut(BaseModel):
    id: int
    course: CourseListItem

    model_config = {"from_attributes": True}


class CartAdd(BaseModel):
    course_id: int


class OrderItemOut(BaseModel):
    id: int
    course_id: int
    price: Decimal

    model_config = {"from_attributes": True}


class PaymentOut(BaseModel):
    id: int
    amount: Decimal
    status: PaymentStatus
    paid_at: datetime | None

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    total: Decimal
    status: OrderStatus
    created_at: datetime
    items: list[OrderItemOut]
    payment: PaymentOut | None = None

    model_config = {"from_attributes": True}
