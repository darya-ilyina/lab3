# FoodGo — lab3

Веб-приложение сервиса доставки еды. Проект сохраняет исходные возможности лабораторной работы №3 (`GET /calculate`, `GET /db-check`) и расширяет их до сервиса FoodGo.

## Технологии

- Python 3.11+;
- FastAPI и Uvicorn;
- PostgreSQL;
- SQLAlchemy 2 (асинхронный ORM);
- Alembic;
- HTML, CSS, JavaScript.

## 1. Подготовка

Открой PowerShell в папке `lab3` и создай виртуальное окружение:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

Если PowerShell блокирует активацию, выполни для текущего окна:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 2. PostgreSQL

Создай базу данных `foodgo` в PostgreSQL (например, через DBeaver или psql):

```sql
CREATE DATABASE foodgo;
```

Скопируй `.env.example` в `.env` и укажи свои параметры подключения:

```powershell
Copy-Item .env.example .env
notepad .env
```

Пример `.env`:

```dotenv
DB_USER=postgres
DB_PASSWORD=твой_пароль_postgres
DB_HOST=localhost
DB_PORT=5432
DB_NAME=foodgo
```

Не загружай `.env` в GitHub.

## 3. Создание таблиц и тестовые данные

```powershell
py -m alembic upgrade head
py seed_data.py
```

Скрипт `seed_data.py` безопасно добавляет недостающие записи и не дублирует базовые тестовые данные при повторном запуске. При пустой БД он создаёт 11 аккаунтов, 12 блюд, 5 статусов, 11 заказов и 23 позиции заказа.

### Тестовые учётные записи

У всех тестовых пользователей пароль `FoodGo123!`.

| Роль | Email |
|---|---|
| USER | `user@foodgo.local` |
| USER | `user2@foodgo.local` |
| OPERATOR | `operator@foodgo.local` |
| ADMIN | `admin@foodgo.local` |

У тестовых аккаунтов email уже подтверждён. Для проверки регистрации создай новый аккаунт через интерфейс.

## 4. Запуск

```powershell
py -m uvicorn main:app --reload
```

Открой сайт: http://127.0.0.1:8000

Проверка API через терминал: http://127.0.0.1:8000/api/v1/dishes (GET). Не требуется Swagger для обычной проверки.

## 5. Проверки через PowerShell

Проверить главную страницу:

```powershell
(Invoke-WebRequest http://127.0.0.1:8000).StatusCode
```

Проверить меню:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/dishes
```

Проверить сохранённую лабораторную функцию:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/calculate?L=1&U=5"
```

Ожидаемый результат: сумма `15`, произведение `120`.

Проверить подключение к БД:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/db-check
```

## 6. Авторизация API

После входа сервер возвращает `data.id`. Передавай его в заголовке `X-User-Id` для защищённых методов. Интерфейс делает это автоматически.

Пример входа из PowerShell:

```powershell
$body = @{ email = 'user@foodgo.local'; password = 'FoodGo123!' } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType 'application/json' -Body $body
$userId = $login.data.id
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/account -Headers @{ 'X-User-Id' = $userId }
```

## 7. Структура проекта

```text
lab3/
├── controllers/       # HTTP-маршруты и обработчики запросов
├── repositories/     # доступ к данным через SQLAlchemy
├── services/         # общие проверки доступа и сериализация
├── schemas/          # место для DTO-схем
├── models.py         # ORM-сущности и ограничения БД
├── database.py       # асинхронное подключение к PostgreSQL
├── migrations/       # миграции Alembic
├── seed_data.py      # тестовое наполнение таблиц
├── main.py           # создание FastAPI, middleware и запуск маршрутов
└── static/           # HTML, CSS, JavaScript интерфейса
```

## Важные замечания

- Для учебного проекта авторизация реализована через `X-User-Id` и флаг `is_logged_in`, как задано в ТЗ. Это демонстрационная схема, а не замена полноценным токенам для публичного production-сервиса.
- Подтверждение email в текущем ТЗ — отдельный endpoint, который принимает email и выставляет `email_confirmed = true`; отправка реального письма в требованиях исходного проекта не заложена.
- Заказы создаются только сервером: итоговая цена рассчитывается из актуальных цен блюд, а `unit_price` сохраняет цену на момент оформления.
- Удаление блюд и заказов не реализовано: связи защищены внешними ключами `RESTRICT`.
- Ограничение запросов — 60 API-запросов в минуту на IP в рамках одного процесса приложения.
