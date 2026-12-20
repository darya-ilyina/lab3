from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Account, Dish, Order, OrderItem, OrderStatus
from services.common import current_account, require_roles, error
from services.serializers import account_data, dish_data, order_data
from schemas.requests import DishInput, AvailabilityInput, OrderLineInput, OrderInput, StatusInput, AccountEditInput, OperatorInput
from services.order_service import OrderService
from repositories.base import DishRepository, OrderRepository
from controllers.auth import hash_password

router = APIRouter(prefix="/api/v1", tags=["FoodGo"])


@router.get("/account")
async def get_account(user: Account = Depends(current_account)):
    return {"data": account_data(user)}


@router.post("/auth/logout")
async def logout(user: Account = Depends(current_account), db: AsyncSession = Depends(get_db)):
    user.is_logged_in = False
    await db.commit()
    return {"data": {"loggedOut": True}}


@router.get("/order-statuses")
async def statuses(user: Account = Depends(current_account), db: AsyncSession = Depends(get_db)):
    rows = (await db.scalars(select(OrderStatus).order_by(OrderStatus.sort_order))).all()
    return {"data": [{"code": x.code, "title": x.title, "sortOrder": x.sort_order} for x in rows]}


@router.get("/dishes")
async def list_dishes(includeUnavailable: bool = False, x_user_id: str | None = Header(default=None), db: AsyncSession = Depends(get_db)):
    # гость видит только доступные блюда; расширенный список доступен сотрудникам
    if includeUnavailable:
        if not x_user_id:
            error("FORBIDDEN", "Недостаточно прав", 403)
        try:
            staff = await db.get(Account, UUID(x_user_id))
        except ValueError:
            error("VALIDATION_ERROR", "Некорректный X-User-Id", 400)
        if staff is None or not staff.is_logged_in or staff.is_blocked or staff.rolename not in ("OPERATOR", "ADMIN"):
            error("FORBIDDEN", "Недостаточно прав", 403)
    rows = await DishRepository(db).all(include_unavailable=includeUnavailable)
    return {"data": [dish_data(x) for x in rows]}


@router.get("/dishes/{dish_id}")
async def get_dish(dish_id: UUID, db: AsyncSession = Depends(get_db)):
    dish = await DishRepository(db).get(dish_id)
    if not dish or not dish.is_available:
        error("DISH_NOT_FOUND", "Блюдо не найдено", 404)
    return {"data": dish_data(dish)}


@router.post("/dishes", status_code=201)
async def create_dish(data: DishInput, user: Account = Depends(require_roles("ADMIN")), db: AsyncSession = Depends(get_db)):
    if await db.scalar(select(Dish).where(Dish.name.ilike(data.name.strip()))):
        error("DISH_ALREADY_EXISTS", "Блюдо с таким названием уже существует", 409)
    dish = Dish(name=data.name.strip(), description=data.description, price=data.price, is_available=data.isAvailable)
    db.add(dish)
    await db.commit()
    await db.refresh(dish)
    return {"data": dish_data(dish)}


@router.patch("/dishes/{dish_id}")
async def edit_dish(dish_id: UUID, data: DishInput, user: Account = Depends(require_roles("ADMIN")), db: AsyncSession = Depends(get_db)):
    dish = await db.get(Dish, dish_id)
    if not dish:
        error("DISH_NOT_FOUND", "Блюдо не найдено", 404)
    dish.name, dish.description, dish.price, dish.is_available = data.name.strip(), data.description, data.price, data.isAvailable
    await db.commit()
    await db.refresh(dish)
    return {"data": dish_data(dish)}


@router.patch("/dishes/{dish_id}/availability")
async def set_availability(dish_id: UUID, data: AvailabilityInput, user: Account = Depends(require_roles("OPERATOR", "ADMIN")), db: AsyncSession = Depends(get_db)):
    dish = await db.get(Dish, dish_id)
    if not dish:
        error("DISH_NOT_FOUND", "Блюдо не найдено", 404)
    dish.is_available = data.isAvailable
    await db.commit()
    return {"data": dish_data(dish)}


@router.get("/orders")
async def list_orders(status: str | None = None, user: Account = Depends(current_account), db: AsyncSession = Depends(get_db)):
    query = select(Order).order_by(Order.created_at.desc())
    if user.rolename == "USER":
        query = query.where(Order.account_id == user.id)
    if status:
        query = query.where(Order.status_code == status.upper())
    rows = (await db.scalars(query)).all()
    return {"data": [order_data(x) for x in rows]}


@router.get("/orders/{order_id}")
async def get_order(order_id: UUID, user: Account = Depends(current_account), db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if not order:
        error("ORDER_NOT_FOUND", "Заказ не найден", 404)
    if user.rolename == "USER" and order.account_id != user.id:
        error("FORBIDDEN", "Нет доступа к этому заказу", 403)
    items = (await db.scalars(select(OrderItem).where(OrderItem.order_id == order.id))).all()
    return {"data": order_data(order, items)}


@router.post("/orders", status_code=201)
async def create_order(data: OrderInput, user: Account = Depends(require_roles("USER")), db: AsyncSession = Depends(get_db)):
    if not data.deliveryAddress.strip():
        error("VALIDATION_ERROR", "Адрес доставки обязателен", 400)
    ids = [line.dishId for line in data.items]
    if not OrderService.validate_unique_dishes(data.items):
        error("VALIDATION_ERROR", "Нельзя повторять одно блюдо в заказе", 400)
    dishes = {d.id: d for d in (await db.scalars(select(Dish).where(Dish.id.in_(ids)))).all()}
    if len(dishes) != len(ids) or any(not dishes[x].is_available for x in ids):
        error("DISH_UNAVAILABLE", "Одно или несколько блюд недоступны", 409)
    total = OrderService.calculate_total(data.items, dishes)
    order = Order(account_id=user.id, delivery_address=data.deliveryAddress.strip(), total_price=total, status_code="NEW")
    db.add(order)
    await db.flush()
    for line in data.items:
        db.add(OrderItem(order_id=order.id, dish_id=line.dishId, quantity=line.quantity, unit_price=dishes[line.dishId].price))
    await db.commit()
    await db.refresh(order)
    return {"data": order_data(order)}


@router.post("/orders/{order_id}/cancel")
async def cancel_order(order_id: UUID, user: Account = Depends(require_roles("USER")), db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if not order or order.account_id != user.id:
        error("ORDER_NOT_FOUND", "Заказ не найден", 404)
    if order.status_code != "NEW":
        error("ORDER_CANNOT_BE_CANCELLED", "Можно отменить только новый заказ", 409)
    order.status_code = "CANCELLED"
    await db.commit()
    return {"data": order_data(order)}


@router.patch("/orders/{order_id}/status")
async def change_status(order_id: UUID, data: StatusInput, user: Account = Depends(require_roles("OPERATOR", "ADMIN")), db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if not order:
        error("ORDER_NOT_FOUND", "Заказ не найден", 404)
    allowed = {"NEW": "COOKING", "COOKING": "DELIVERING", "DELIVERING": "DELIVERED"}
    if allowed.get(order.status_code) != data.status.upper():
        error("INVALID_STATUS_TRANSITION", "Недопустимый переход статуса", 409)
    order.status_code = data.status.upper()
    await db.commit()
    return {"data": order_data(order)}


@router.get("/users")
async def list_users(user: Account = Depends(require_roles("OPERATOR", "ADMIN")), db: AsyncSession = Depends(get_db)):
    rows = (await db.scalars(select(Account).where(Account.rolename == "USER").order_by(Account.full_name))).all()
    return {"data": [account_data(x) for x in rows]}


@router.patch("/users/{user_id}")
async def edit_user(user_id: UUID, data: AccountEditInput, user: Account = Depends(require_roles("OPERATOR", "ADMIN")), db: AsyncSession = Depends(get_db)):
    account = await db.get(Account, user_id)
    if not account or account.rolename != "USER":
        error("ACCOUNT_NOT_FOUND", "Пользователь не найден", 404)
    for key, value in [("full_name", data.fullName), ("phone", data.phone), ("address", data.address)]:
        if value is not None:
            setattr(account, key, value.strip() if isinstance(value, str) else value)
    await db.commit()
    return {"data": account_data(account)}


@router.get("/operators")
async def list_operators(user: Account = Depends(require_roles("ADMIN")), db: AsyncSession = Depends(get_db)):
    rows = (await db.scalars(select(Account).where(Account.rolename == "OPERATOR").order_by(Account.full_name))).all()
    return {"data": [account_data(x) for x in rows]}


@router.get("/operators/{operator_id}")
async def get_operator(operator_id: UUID, user: Account = Depends(require_roles("ADMIN")), db: AsyncSession = Depends(get_db)):
    account = await db.get(Account, operator_id)
    if not account or account.rolename != "OPERATOR":
        error("ACCOUNT_NOT_FOUND", "Оператор не найден", 404)
    return {"data": account_data(account)}


@router.post("/operators", status_code=201)
async def create_operator(data: OperatorInput, user: Account = Depends(require_roles("ADMIN")), db: AsyncSession = Depends(get_db)):
    email = str(data.email).lower()
    if await db.scalar(select(Account).where(Account.email == email)):
        error("EMAIL_ALREADY_EXISTS", "Email уже зарегистрирован", 409)
    account = Account(email=email, password_hash=hash_password(data.password), full_name=data.fullName.strip(), rolename="OPERATOR", email_confirmed=True, is_logged_in=False, is_blocked=False)
    db.add(account)
    await db.commit()
    await db.refresh(account)
    return {"data": account_data(account)}


@router.patch("/operators/{operator_id}")
async def edit_operator(operator_id: UUID, data: AccountEditInput, user: Account = Depends(require_roles("ADMIN")), db: AsyncSession = Depends(get_db)):
    account = await db.get(Account, operator_id)
    if not account or account.rolename != "OPERATOR":
        error("ACCOUNT_NOT_FOUND", "Оператор не найден", 404)
    for key, value in [("full_name", data.fullName), ("phone", data.phone), ("address", data.address)]:
        if value is not None:
            setattr(account, key, value.strip() if isinstance(value, str) else value)
    if data.isBlocked is not None:
        account.is_blocked = data.isBlocked
        if data.isBlocked:
            account.is_logged_in = False
    await db.commit()
    return {"data": account_data(account)}
