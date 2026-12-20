import uuid
from datetime import datetime
from sqlalchemy import Index
from decimal import Decimal

from sqlalchemy import (
    String, Text, Boolean, DateTime, SmallInteger,
    Numeric, ForeignKey, CheckConstraint,
    UniqueConstraint, text
)
from sqlalchemy.orm import Mapped, mapped_column

from sqlalchemy import Uuid
from database import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32))
    address: Mapped[str | None] = mapped_column(String(500))
    rolename: Mapped[str] = mapped_column(String(16), nullable=False)
    email_confirmed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_logged_in: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_blocked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    __table_args__ = (
        CheckConstraint(
            "rolename IN ('USER', 'OPERATOR', 'ADMIN')",
            name="check_account_rolename"
        ),
    )


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000))
    price: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)

    is_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    __table_args__ = (
        CheckConstraint(
            "btrim(name) <> ''",
            name="check_dish_name"
        ),
        CheckConstraint(
            "price > 0 AND price <= 9999.99",
            name="check_dish_price"
        ),
        Index(
            "uq_dishes_name_lower",
            text("lower(name)"),
            unique=True
        ),
    )


class OrderStatus(Base):
    __tablename__ = "order_statuses"

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    title: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True
    )
    sort_order: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, unique=True
    )


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False
    )
    status_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("order_statuses.code", ondelete="RESTRICT"),
        nullable=False,
        server_default=text("'NEW'")
    )
    delivery_address: Mapped[str] = mapped_column(
        String(500), nullable=False
    )
    total_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=text("CURRENT_TIMESTAMP")
    )

    __table_args__ = (
        CheckConstraint(
            "btrim(delivery_address) <> ''",
            name="check_order_address"
        ),
        CheckConstraint(
            "total_price >= 0",
            name="check_order_total_price"
        ),
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("orders.id", ondelete="RESTRICT"),
        primary_key=True
    )
    dish_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("dishes.id", ondelete="RESTRICT"),
        primary_key=True
    )
    quantity: Mapped[int] = mapped_column(
        SmallInteger, nullable=False
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0 AND quantity < 100",
            name="check_order_item_quantity"
        ),
        CheckConstraint(
            "unit_price > 0",
            name="check_order_item_price"
        ),
    )