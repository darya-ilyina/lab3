from fastapi import FastAPI, HTTPException, Query, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from controllers.auth import router as auth_router


app = FastAPI(
    title="FoodGo API",
    description="API приложения доставки еды",
    version="1.0.0"
)


# Подключение авторизации
app.include_router(auth_router)


# Обработка ошибок валидации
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


# Модель ответа калькулятора из лабораторной работы №3
class CalculationResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    L: int
    U: int
    sum: int
    product: int


# Калькулятор из лабораторной работы №3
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


# Проверка подключения к базе данных
@app.get("/db-check")
async def db_check(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT 1"))
    return {"database": "connected", "result": result.scalar()}


# Подключение статических файлов Frontend
app.mount("/static", StaticFiles(directory="static"), name="static")


# Главная страница FoodGo
@app.get("/")
async def home():
    return FileResponse("static/index.html")
