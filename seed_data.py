import asyncio
from decimal import Decimal
from sqlalchemy import select
from database import SessionLocal, engine
from models import Account, Dish, OrderStatus, Order, OrderItem
from controllers.auth import hash_password

STATUSES = [
    ("NEW", "Новый", 1),
    ("COOKING", "Готовится", 2),
    ("DELIVERING", "В доставке", 3),
    ("DELIVERED", "Доставлен", 4),
    ("CANCELLED", "Отменён", 5),
]
DISHES = [
    ("Бургер FoodGo", "Сочная котлета, сыр, овощи и фирменный соус.", "18.90", True),
    ("Паста Карбонара", "Паста, сливочный соус, сыр и специи.", "17.50", True),
    ("Пицца Маргарита", "Томатный соус, моцарелла и базилик.", "21.00", True),
    ("Боул с курицей", "Курица, рис, овощи и лёгкая заправка.", "19.40", True),
    ("Салат Цезарь", "Курица, салат, сухарики и соус.", "15.80", True),
    ("Картофель фри", "Хрустящий картофель с солью.", "6.50", True),
    ("Наггетсы", "Куриные кусочки в хрустящей панировке.", "9.90", True),
    ("Сырные шарики", "Горячая закуска с тянущимся сыром.", "8.90", True),
    ("Томатный суп", "Нежный суп с томатами и зеленью.", "11.20", True),
    ("Лимонад цитрусовый", "Домашний лимонад с лимоном и апельсином.", "5.50", True),
    ("Морс ягодный", "Ягодный морс собственного приготовления.", "4.80", True),
    ("Чизкейк", "Нежный десерт с ванильными нотами.", "8.20", False),
]
ACCOUNTS = [
    ("user@foodgo.local", "Иван Иванов", "USER"),
    ("user2@foodgo.local", "Анна Смирнова", "USER"),
    ("user3@foodgo.local", "Максим Петров", "USER"),
    ("user4@foodgo.local", "Елена Козлова", "USER"),
    ("user5@foodgo.local", "Артём Соколов", "USER"),
    ("user6@foodgo.local", "Мария Волкова", "USER"),
    ("user7@foodgo.local", "Даниил Морозов", "USER"),
    ("user8@foodgo.local", "Полина Новикова", "USER"),
    ("operator@foodgo.local", "Пётр Оператор", "OPERATOR"),
    ("operator2@foodgo.local", "Ольга Оператор", "OPERATOR"),
    ("admin@foodgo.local", "Администратор FoodGo", "ADMIN"),
]

async def main():
    async with SessionLocal() as db:
        accounts = {}
        for email, name, role in ACCOUNTS:
            account = await db.scalar(select(Account).where(Account.email == email))
            if account is None:
                account = Account(email=email, password_hash=hash_password("FoodGo123!"), full_name=name,
                                  rolename=role, email_confirmed=True, is_logged_in=False, is_blocked=False)
                db.add(account)
            accounts[email] = account
        for code, title, order in STATUSES:
            if await db.get(OrderStatus, code) is None:
                db.add(OrderStatus(code=code, title=title, sort_order=order))
        dishes = {}
        for name, description, price, available in DISHES:
            dish = await db.scalar(select(Dish).where(Dish.name == name))
            if dish is None:
                dish = Dish(name=name, description=description, price=Decimal(price), is_available=available)
                db.add(dish)
            dishes[name] = dish
        await db.flush()
        if await db.scalar(select(Order.id).limit(1)) is None:
            examples = [
                ("user@foodgo.local", "NEW", "Минск, ул. Ленина, 10", [("Бургер FoodGo", 2), ("Лимонад цитрусовый", 1)]),
                ("user2@foodgo.local", "COOKING", "Минск, пр-т Победителей, 25", [("Паста Карбонара", 1), ("Салат Цезарь", 1)]),
                ("user3@foodgo.local", "DELIVERED", "Минск, ул. Немига, 5", [("Пицца Маргарита", 1), ("Чизкейк", 1)]),
                ("user4@foodgo.local", "DELIVERING", "Минск, ул. Сурганова, 12", [("Боул с курицей", 1), ("Морс ягодный", 2)]),
                ("user5@foodgo.local", "NEW", "Минск, ул. Кальварийская, 8", [("Картофель фри", 2), ("Наггетсы", 1)]),
                ("user6@foodgo.local", "CANCELLED", "Минск, ул. Орловская, 20", [("Сырные шарики", 1), ("Лимонад цитрусовый", 1)]),
                ("user7@foodgo.local", "DELIVERED", "Минск, ул. Богдановича, 44", [("Томатный суп", 1), ("Чизкейк", 1)]),
                ("user8@foodgo.local", "COOKING", "Минск, ул. Притыцкого, 6", [("Бургер FoodGo", 1), ("Картофель фри", 1)]),
                ("user@foodgo.local", "DELIVERING", "Минск, ул. Куйбышева, 18", [("Пицца Маргарита", 1), ("Морс ягодный", 1)]),
                ("user2@foodgo.local", "NEW", "Минск, ул. Якуба Коласа, 3", [("Паста Карбонара", 1), ("Сырные шарики", 1)]),
                ("user3@foodgo.local", "DELIVERED", "Минск, ул. Московская, 14", [("Салат Цезарь", 1), ("Томатный суп", 1), ("Лимонад цитрусовый", 1)]),
            ]
            for email, status, address, lines in examples:
                total = sum((dishes[name].price * qty for name, qty in lines), Decimal("0.00"))
                order = Order(account_id=accounts[email].id, status_code=status, delivery_address=address, total_price=total)
                db.add(order)
                await db.flush()
                for name, qty in lines:
                    db.add(OrderItem(order_id=order.id, dish_id=dishes[name].id, quantity=qty, unit_price=dishes[name].price))
        await db.commit()
    await engine.dispose()
    print("Тестовые данные добавлены.")
    print("Тестовый пароль для всех учётных записей: FoodGo123!")
    for email, _, role in ACCOUNTS:
        print(f"{role:8} {email}")

if __name__ == "__main__":
    asyncio.run(main())
