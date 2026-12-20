from fastapi import FastAPI, HTTPException, Query, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from controllers.auth import router as auth_router
from controllers.api import router as api_router
from collections import defaultdict, deque
from time import time


app = FastAPI(
    title="FoodGo API",
    description="API приложения доставки еды",
    version="1.0.0"
)


# подключение авторизации
app.include_router(auth_router)
app.include_router(api_router)

# ограничиваем частоту обращений к api
_requests = defaultdict(deque)

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        now = time()
        client = request.client.host if request.client else "unknown"
        bucket = _requests[client]
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        if len(bucket) >= 60:
            return JSONResponse(status_code=429, headers={"Retry-After": "60"}, content={"error": {"code": "RATE_LIMIT_EXCEEDED", "message": "Превышен лимит запросов", "details": []}})
        bucket.append(now)
    return await call_next(request)

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        payload = {"error": {"code": detail.get("code", "REQUEST_ERROR"), "message": detail.get("message", "Ошибка запроса"), "details": detail.get("details", [])}}
    else:
        payload = {"error": {"code": "REQUEST_ERROR", "message": str(detail), "details": []}}
    return JSONResponse(status_code=exc.status_code, headers=exc.headers, content=payload)


# обработка ошибок валидации
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    details = []

    for error in exc.errors():
        details.append({
            "field": ".".join(str(x) for x in error["loc"][1:]),
            "message": error["msg"]
        })

    return JSONResponse(
        status_code=400,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Переданные данные не прошли проверку",
                "details": details
            }
        }
    )


# модель ответа калькулятора из лабораторной работы №3
class CalculationResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    L: int
    U: int
    sum: int
    product: int


# калькулятор из лабораторной работы №3
@app.get(
    "/calculate",
    response_model=CalculationResponse,
    summary="Вычисление суммы и произведения чисел"
)
def calculate(
    L: str = Query(description="Нижняя граница диапазона"),
    U: str = Query(description="Верхняя граница диапазона")
):
    try:
        L = int(L)
        U = int(U)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Ошибка ввода: необходимо вводить только целые числа"
        )

    if L < -1000000 or L > 1000000 or U < -1000000 or U > 1000000:
        raise HTTPException(
            status_code=400,
            detail="Числа должны находиться в диапазоне от -1000000 до 1000000"
        )

    if L > U:
        raise HTTPException(
            status_code=400,
            detail="Нижняя граница L не может быть больше верхней границы U"
        )

    if U - L + 1 > 10000:
        raise HTTPException(
            status_code=400,
            detail="Диапазон не должен превышать 10000 чисел"
        )

    numbers = range(L, U + 1)
    total = sum(numbers)

    product = 1
    for number in numbers:
        product *= number

    print(f"Получен диапазон: от {L} до {U}")
    print(f"Сумма чисел: {total}")
    print(f"Произведение чисел: {product}")

    return CalculationResponse(
        L=L,
        U=U,
        sum=total,
        product=product
    )


# проверка подключения к базе данных
@app.get("/db-check")
async def db_check(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT 1"))
    return {"database": "connected", "result": result.scalar()}


# подключение статических файлов frontend
app.mount("/static", StaticFiles(directory="static"), name="static")


# главная страница foodgo
@app.get("/")
async def home():
    return FileResponse("static/index.html")
