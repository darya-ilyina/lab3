# API FoodGo — 23 endpoint

Все маршруты имеют префикс `/api/v1`. Успешные ответы возвращаются в `data`, ошибки — в `error`.

| № | Метод | Путь | Доступ |
|---:|---|---|---|
| 1 | POST | `/auth/register` | Guest |
| 2 | POST | `/auth/confirm-email` | Guest |
| 3 | POST | `/auth/login` | Guest |
| 4 | POST | `/auth/password-reset` | Guest |
| 5 | GET | `/account` | USER, OPERATOR, ADMIN |
| 6 | POST | `/auth/logout` | USER, OPERATOR, ADMIN |
| 7 | GET | `/order-statuses` | USER, OPERATOR, ADMIN |
| 8 | GET | `/dishes` | Все роли; недоступные блюда — только OPERATOR/ADMIN с `includeUnavailable=true` |
| 9 | GET | `/dishes/{dish_id}` | Все роли |
| 10 | POST | `/dishes` | ADMIN |
| 11 | PATCH | `/dishes/{dish_id}` | ADMIN |
| 12 | PATCH | `/dishes/{dish_id}/availability` | OPERATOR, ADMIN |
| 13 | GET | `/orders` | USER — свои; OPERATOR/ADMIN — все |
| 14 | GET | `/orders/{order_id}` | USER — свой; OPERATOR/ADMIN — любой |
| 15 | POST | `/orders` | USER |
| 16 | POST | `/orders/{order_id}/cancel` | USER — свой заказ со статусом NEW |
| 17 | PATCH | `/orders/{order_id}/status` | OPERATOR, ADMIN |
| 18 | GET | `/users` | OPERATOR, ADMIN |
| 19 | PATCH | `/users/{user_id}` | OPERATOR, ADMIN |
| 20 | GET | `/operators` | ADMIN |
| 21 | GET | `/operators/{operator_id}` | ADMIN |
| 22 | POST | `/operators` | ADMIN |
| 23 | PATCH | `/operators/{operator_id}` | ADMIN |

Для защищённых методов передаётся `X-User-Id`, который возвращается при успешном входе. Это соответствует учебному контракту проекта.
