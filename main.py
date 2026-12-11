
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict

app = FastAPI(
    title="Калькулятор диапазона",
    description="Вычисление суммы и произведения целых чисел от L до U включительно.",
    version="1.0.0"
)


class CalculationResponse(BaseModel):
    model_config = ConfigDict(strict=True)

    L: int
    U: int
    sum: int
    product: int


@app.get("/")
def home():
    return {"message": "Сервер работает!"}


@app.get(
    "/calculate",
    response_model=CalculationResponse,
    summary="Вычисление суммы и произведения чисел"
)
def calculate(
L: str = Query(description="Нижняя граница диапазона"),
U: str = Query(description="Верхняя граница диапазона")
):
    # буквы
    try:
        L = int(L)
        U = int(U)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Ошибка ввода: необходимо вводить только целые числа"
        )

# огр на число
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

    