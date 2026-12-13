"""Головний файл: створює застосунок FastAPI і збирає разом усі частини."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import ALLOWED_ORIGINS, APP_VERSION
from app.database import init_db
from app.logging_mw import add_request_logging
from app.nbu import RatesUnavailable
from app.rate_limit import check_rate_limit
from app.routers import categories, expenses, rates, reports, service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Виконується один раз під час старту: створюємо таблиці та початкові дані."""
    init_db()
    yield


# Групи ендпоінтів у Swagger (/docs) — у такому порядку
TAGS = [
    {"name": "Категорії", "description": "Довідник категорій витрат"},
    {"name": "Витрати", "description": "Облік витрат у різних валютах"},
    {"name": "Курси НБУ", "description": "Офіційні курси НБУ (з кешем у базі)"},
    {"name": "Звіти та конвертація", "description": "Підсумки в гривнях і конвертер валют"},
    {"name": "Службові", "description": "Публічні: версія, стан сервісу, автор (ключ не потрібен)"},
]

app = FastAPI(
    title="Wallet API — гаманець витрат з курсами НБУ",
    version=APP_VERSION,
    description="Курсова робота: облік витрат у різних валютах з перерахунком у гривні за курсом НБУ.",
    openapi_tags=TAGS,
    lifespan=lifespan,
)

# Основні ендпоінти: потрібен правильний X-API-Key і діє ліміт 60 запитів/хв на ключ.
# check_rate_limit всередині спочатку викликає перевірку ключа (require_api_key).
protected = [Depends(check_rate_limit)]

app.include_router(categories.router, dependencies=protected)
app.include_router(expenses.router, dependencies=protected)
app.include_router(rates.router, dependencies=protected)
app.include_router(reports.router, dependencies=protected)

# Службові ендпоінти — публічні, без ключа
app.include_router(service.router)

# Журнал усіх запитів (ключ маскується)
add_request_logging(app)

# CORS: дозволяємо сайту на основному домені звертатися до API на піддомені api.
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["X-API-Key", "Content-Type"],
)


@app.exception_handler(RatesUnavailable)
async def rates_unavailable_handler(request: Request, exc: RatesUnavailable):
    """НБУ недоступний і кешу немає → зрозуміла відповідь 503 замість падіння з 500."""
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def root():
    """Коротка інформація про сервіс (щоб у браузері було видно, що API працює)."""
    return {"service": "Wallet API", "docs": "/docs"}
