from decimal import Decimal


class OrderService:
    @staticmethod
    def calculate_total(lines, dishes):
        """Считает итог по ценам из БД, а не по данным браузера."""
        return sum((dishes[line.dishId].price * line.quantity for line in lines), Decimal("0.00"))

    @staticmethod
    def validate_unique_dishes(lines):
        ids = [line.dishId for line in lines]
        return len(ids) == len(set(ids))
