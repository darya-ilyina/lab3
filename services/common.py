from uuid import UUID
from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Account


async def current_account(
    x_user_id: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db)
) -> Account:
    if not x_user_id:
        raise HTTPException(401, detail={"code": "UNAUTHORIZED", "message": "Требуется авторизация"})
    try:
        account_id = UUID(x_user_id)
    except ValueError:
        raise HTTPException(400, detail={"code": "VALIDATION_ERROR", "message": "Некорректный X-User-Id"})
    account = await db.get(Account, account_id)
    if account is None or not account.is_logged_in:
        raise HTTPException(401, detail={"code": "UNAUTHORIZED", "message": "Сессия не найдена"})
    if account.is_blocked:
        raise HTTPException(403, detail={"code": "ACCOUNT_BLOCKED", "message": "Учётная запись заблокирована"})
    return account


def require_roles(*roles):
    async def checker(account: Account = Depends(current_account)):
        if account.rolename not in roles:
            raise HTTPException(403, detail={"code": "FORBIDDEN", "message": "Недостаточно прав"})
        return account
    return checker


def error(code, message, status):
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


def error_payload(exc):
    detail = exc.detail
    if isinstance(detail, dict):
        return {"error": {"code": detail.get("code", "REQUEST_ERROR"), "message": detail.get("message", "Ошибка запроса"), "details": detail.get("details", [])}}
    return {"error": {"code": "REQUEST_ERROR", "message": str(detail), "details": []}}
