import hashlib
import re
from uuid import UUID

import bcrypt
from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Account


router = APIRouter(prefix="/api/v1/auth", tags=["Авторизация"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    fullName: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).lower()

    @field_validator("fullName")
    @classmethod
    def validate_full_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("ФИО не может быть пустым")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if not re.search(r"[A-Za-zА-Яа-я]", value):
            raise ValueError("Пароль должен содержать буквы")
        if not re.search(r"\d", value):
            raise ValueError("Пароль должен содержать цифры")
        return value


def hash_password(password: str) -> str:
    # Предварительный SHA-256 позволяет поддержать пароли длиннее 72 байт.
    password_bytes = hashlib.sha256(password.encode("utf-8")).digest()
    return bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    ).decode("utf-8")


@router.post("/register", status_code=201)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    x_user_id: str | None = Header(default=None)
):
    # Проверяем, не авторизован ли уже пользователь.
    if x_user_id:
        try:
            user_id = UUID(x_user_id)
        except ValueError:
            user_id = None

        if user_id:
            result = await db.execute(
                select(Account).where(
                    Account.id == user_id,
                    Account.is_logged_in.is_(True)
                )
            )
            if result.scalar_one_or_none():
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "ALREADY_AUTHENTICATED",
                            "message": "Пользователь уже авторизован",
                            "details": []
                        }
                    }
                )

    # Проверяем, существует ли такой email.
    result = await db.execute(
        select(Account).where(Account.email == data.email)
    )
    existing_account = result.scalar_one_or_none()

    if existing_account:
        return JSONResponse(
            status_code=409,
            content={
                "error": {
                    "code": "EMAIL_ALREADY_EXISTS",
                    "message": "Этот email уже зарегистрирован",
                    "details": []
                }
            }
        )

    # Создаём новую учётную запись.
    account = Account(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.fullName,
        rolename="USER",
        email_confirmed=False,
        is_logged_in=False,
        is_blocked=False
    )

    db.add(account)
    await db.commit()
    await db.refresh(account)

    return {
        "data": {
            "accountId": str(account.id),
            "email": account.email
        }
    }




class ConfirmEmailRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).lower()


@router.post("/confirm-email")
async def confirm_email(
    data: ConfirmEmailRequest,
    db: AsyncSession = Depends(get_db),
    x_user_id: str | None = Header(default=None)
):
    # Проверяем, не авторизован ли уже пользователь.
    if x_user_id:
        try:
            user_id = UUID(x_user_id)
        except ValueError:
            user_id = None

        if user_id:
            result = await db.execute(
                select(Account).where(
                    Account.id == user_id,
                    Account.is_logged_in.is_(True)
                )
            )

            if result.scalar_one_or_none():
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "ALREADY_AUTHENTICATED",
                            "message": "Пользователь уже авторизован",
                            "details": []
                        }
                    }
                )

    # Ищем учётную запись по email.
    result = await db.execute(
        select(Account).where(Account.email == data.email)
    )

    account = result.scalar_one_or_none()

    # Если учётная запись не найдена.
    if account is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": {
                    "code": "ACCOUNT_NOT_FOUND",
                    "message": "Учётная запись не найдена",
                    "details": []
                }
            }
        )

    # Проверяем, не подтверждён ли email ранее.
    if account.email_confirmed:
        return JSONResponse(
            status_code=409,
            content={
                "error": {
                    "code": "EMAIL_ALREADY_CONFIRMED",
                    "message": "Email уже подтверждён",
                    "details": []
                }
            }
        )

    # Подтверждаем email.
    account.email_confirmed = True

    await db.commit()

    return {
        "data": {
            "emailConfirmed": True
        }
    }


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).lower()


@router.post("/login")
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
    x_user_id: str | None = Header(default=None)
):
    # Проверяем, не авторизован ли уже пользователь
    if x_user_id:
        try:
            current_user_id = UUID(x_user_id)
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Некорректный X-User-Id"
                    }
                }
            )

        result = await db.execute(
            select(Account).where(
                Account.id == current_user_id,
                Account.is_logged_in.is_(True)
            )
        )

        current_user = result.scalar_one_or_none()

        if current_user:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "ALREADY_AUTHENTICATED",
                        "message": "Пользователь уже авторизован"
                    }
                }
            )

    # Ищем аккаунт по email
    result = await db.execute(
        select(Account).where(Account.email == data.email)
    )

    account = result.scalar_one_or_none()

    # Проверяем email и пароль
    if account is None:
        return JSONResponse(
            status_code=401,
            content={
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "Неверный email или пароль"
                }
            }
        )

    password_bytes = hashlib.sha256(
        data.password.encode("utf-8")
    ).digest()

    password_is_valid = bcrypt.checkpw(
        password_bytes,
        account.password_hash.encode("utf-8")
    )

    if not password_is_valid:
        return JSONResponse(
            status_code=401,
            content={
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "Неверный email или пароль"
                }
            }
        )

    # Проверяем подтверждение email
    if not account.email_confirmed:
        return JSONResponse(
            status_code=403,
            content={
                "error": {
                    "code": "EMAIL_NOT_CONFIRMED",
                    "message": "Email не подтверждён"
                }
            }
        )

    # Проверяем блокировку аккаунта
    if account.is_blocked:
        return JSONResponse(
            status_code=403,
            content={
                "error": {
                    "code": "ACCOUNT_BLOCKED",
                    "message": "Учётная запись заблокирована"
                }
            }
        )

    # Включаем флаг авторизации
    account.is_logged_in = True

    await db.commit()
    await db.refresh(account)

    return {
        "data": {
            "id": str(account.id),
            "email": account.email,
            "fullName": account.full_name,
            "role": account.rolename
        }
    }



# модель запроса для восстановления пароля
class PasswordResetRequest(BaseModel):
    email: EmailStr
    newPassword: str = Field(min_length=8, max_length=128)

    # приводим email к нижнему регистру
    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).lower()

    # проверяем сложность нового пароля
    @field_validator("newPassword")
    @classmethod
    def validate_password(cls, value):
        if not re.search(r"[A-Za-zА-Яа-я]", value):
            raise ValueError("пароль должен содержать буквы")
        if not re.search(r"\d", value):
            raise ValueError("пароль должен содержать цифры")
        return value


# восстановление пароля пользователя
@router.post("/password-reset")
async def password_reset(
    data: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
    x_user_id: str | None = Header(default=None)
):
    # проверяем, не авторизован ли уже пользователь
    if x_user_id:
        try:
            user_uuid = UUID(x_user_id)
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "некорректный идентификатор пользователя"
                    }
                }
            )

        logged_in_user = await db.scalar(
            select(Account).where(
                Account.id == user_uuid,
                Account.is_logged_in == True
            )
        )

        if logged_in_user:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "ALREADY_AUTHENTICATED",
                        "message": "пользователь уже авторизован"
                    }
                }
            )

    # ищем учётную запись по email
    account = await db.scalar(
        select(Account).where(Account.email == data.email)
    )

    # проверяем, существует ли аккаунт
    if account is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": {
                    "code": "ACCOUNT_NOT_FOUND",
                    "message": "учётная запись не найдена"
                }
            }
        )

    # проверяем, подтверждён ли email
    if not account.email_confirmed:
        return JSONResponse(
            status_code=403,
            content={
                "error": {
                    "code": "EMAIL_NOT_CONFIRMED",
                    "message": "email не подтверждён"
                }
            }
        )

    # сохраняем хеш нового пароля и завершаем активную сессию
    account.password_hash = hash_password(data.newPassword)
    account.is_logged_in = False

    await db.commit()

    return {
        "data": {
            "passwordChanged": True
        }
    }






