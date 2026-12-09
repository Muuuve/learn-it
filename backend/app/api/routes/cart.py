from datetime import UTC, datetime
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import CurrentUser, DbSession
from app.models import (
    CartItem,
    Course,
    Enrollment,
    Order,
    OrderItem,
    OrderStatus,
    Payment,
    PaymentStatus,
)
from app.schemas.commerce import CartAdd, CartItemOut, OrderOut

router = APIRouter(tags=["cart"])


@router.get("/cart", response_model=list[CartItemOut])
def get_cart(current_user: CurrentUser, db: DbSession) -> list[CartItem]:
    return list(
        db.scalars(
            select(CartItem)
            .where(CartItem.user_id == current_user.id)
            .options(
                selectinload(CartItem.course).selectinload(Course.category),
                selectinload(CartItem.course).selectinload(Course.teacher),
            )
        ).all()
    )


@router.post("/cart", response_model=CartItemOut, status_code=status.HTTP_201_CREATED)
def add_to_cart(payload: CartAdd, current_user: CurrentUser, db: DbSession) -> CartItem:
    course = db.get(Course, payload.course_id)
    if course is None or not course.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    enrolled = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == current_user.id,
            Enrollment.course_id == course.id,
        )
    )
    if enrolled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already enrolled")

    existing = db.scalar(
        select(CartItem).where(CartItem.user_id == current_user.id, CartItem.course_id == course.id)
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already in cart")

    item = CartItem(user_id=current_user.id, course_id=course.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    item = db.scalar(
        select(CartItem)
        .where(CartItem.id == item.id)
        .options(
            selectinload(CartItem.course).selectinload(Course.category),
            selectinload(CartItem.course).selectinload(Course.teacher),
        )
    )
    assert item is not None
    return item


@router.delete("/cart/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_cart(course_id: int, current_user: CurrentUser, db: DbSession) -> None:
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == current_user.id, CartItem.course_id == course_id)
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")
    db.delete(item)
    db.commit()


@router.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(current_user: CurrentUser, db: DbSession) -> Order:
    items = list(
        db.scalars(
            select(CartItem)
            .where(CartItem.user_id == current_user.id)
            .options(selectinload(CartItem.course))
        ).all()
    )
    if not items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty")

    total = sum((item.course.price for item in items), Decimal("0.00"))
    order = Order(user_id=current_user.id, total=total, status=OrderStatus.PENDING)
    db.add(order)
    db.flush()

    for item in items:
        db.add(OrderItem(order_id=order.id, course_id=item.course_id, price=item.course.price))
        db.delete(item)

    db.commit()
    return _load_order(db, order.id)


@router.post("/orders/{order_id}/pay", response_model=OrderOut)
def pay_order(order_id: int, current_user: CurrentUser, db: DbSession) -> Order:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.user_id == current_user.id)
        .options(selectinload(Order.items), selectinload(Order.payment))
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status == OrderStatus.PAID:
        return _load_order(db, order.id)
    if order.status != OrderStatus.PENDING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order cannot be paid")

    # Mock payment always succeeds
    payment = Payment(
        order_id=order.id,
        amount=order.total,
        status=PaymentStatus.MOCK_SUCCESS,
        paid_at=datetime.now(UTC),
    )
    order.status = OrderStatus.PAID
    db.add(payment)

    for item in order.items:
        exists = db.scalar(
            select(Enrollment).where(
                Enrollment.user_id == current_user.id,
                Enrollment.course_id == item.course_id,
            )
        )
        if not exists:
            db.add(Enrollment(user_id=current_user.id, course_id=item.course_id))
            course = db.get(Course, item.course_id)
            if course:
                course.popularity += 1

    db.commit()
    return _load_order(db, order.id)


@router.get("/orders", response_model=list[OrderOut])
def my_orders(current_user: CurrentUser, db: DbSession) -> list[Order]:
    return list(
        db.scalars(
            select(Order)
            .where(Order.user_id == current_user.id)
            .options(selectinload(Order.items), selectinload(Order.payment))
            .order_by(Order.created_at.desc())
        ).all()
    )


def _load_order(db: DbSession, order_id: int) -> Order:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items), selectinload(Order.payment))
    )
    assert order is not None
    return order
