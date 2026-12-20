from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


class DishInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    price: Decimal = Field(gt=0, le=Decimal("9999.99"))
    isAvailable: bool = True


class AvailabilityInput(BaseModel):
    isAvailable: bool


class OrderLineInput(BaseModel):
    dishId: UUID
    quantity: int = Field(gt=0, lt=100)


class OrderInput(BaseModel):
    deliveryAddress: str = Field(min_length=3, max_length=500)
    items: list[OrderLineInput] = Field(min_length=1)


class StatusInput(BaseModel):
    status: str


class AccountEditInput(BaseModel):
    isBlocked: bool | None = None
    fullName: str | None = Field(default=None, min_length=1, max_length=200)
    phone: str | None = Field(default=None, max_length=32)
    address: str | None = Field(default=None, max_length=500)


class OperatorInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    fullName: str = Field(min_length=1, max_length=200)


