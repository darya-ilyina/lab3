from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Account, Dish, Order, OrderItem, OrderStatus


class AccountRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, account_id):
        return await self.db.get(Account, account_id)

    async def by_email(self, email):
        return await self.db.scalar(select(Account).where(Account.email == email.lower()))

    async def all(self):
        return list((await self.db.scalars(select(Account).order_by(Account.created_at))).all())


class DishRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, dish_id):
        return await self.db.get(Dish, dish_id)

    async def all(self, include_unavailable=False):
        query = select(Dish).order_by(Dish.name)
        if not include_unavailable:
            query = query.where(Dish.is_available.is_(True))
        return list((await self.db.scalars(query)).all())


class OrderRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, order_id):
        return await self.db.get(Order, order_id)

    async def items(self, order_id):
        return list((await self.db.scalars(select(OrderItem).where(OrderItem.order_id == order_id))).all())

    async def all(self):
        return list((await self.db.scalars(select(Order).order_by(Order.created_at.desc()))).all())
