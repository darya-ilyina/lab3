def account_data(account):
    return {"id": str(account.id), "email": account.email, "fullName": account.full_name,
            "phone": account.phone, "address": account.address, "role": account.rolename,
            "emailConfirmed": account.email_confirmed, "isBlocked": account.is_blocked}


def dish_data(dish):
    return {"id": str(dish.id), "name": dish.name, "description": dish.description,
            "price": str(dish.price), "isAvailable": dish.is_available}


def order_data(order, items=None):
    result = {"id": str(order.id), "accountId": str(order.account_id), "status": order.status_code,
              "deliveryAddress": order.delivery_address, "totalPrice": str(order.total_price),
              "createdAt": order.created_at.isoformat()}
    if items is not None:
        result["items"] = [{"dishId": str(i.dish_id), "quantity": i.quantity, "unitPrice": str(i.unit_price)} for i in items]
    return result
