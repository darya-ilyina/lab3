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