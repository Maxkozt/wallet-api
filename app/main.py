"""Головний файл: створює застосунок FastAPI і збирає разом усі частини."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.auth import require_api_key
from app.config import APP_VERSION
from app.database import init_db
from app.routers import categories, expenses


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Виконується один раз під час старту: створюємо таблиці та початкові дані."""
    init_db()
    yield


# Групи ендпоінтів у Swagger (/docs) — у такому порядку
TAGS = [
    {"name": "Категорії", "description": "Довідник категорій витрат"},
    {"name": "Витрати", "description": "Облік витрат у різних валютах"},
]

app = FastAPI(
    title="Wallet API — гаманець витрат з курсами НБУ",
    version=APP_VERSION,
    description="Курсова робота: облік витрат у різних валютах з перерахунком у гривні за курсом НБУ.",
    openapi_tags=TAGS,
    lifespan=lifespan,
)

# Основні ендпоінти доступні лише з правильним ключем у заголовку X-API-Key
protected = [Depends(require_api_key)]

app.include_router(categories.router, dependencies=protected)
app.include_router(expenses.router, dependencies=protected)


@app.get("/", include_in_schema=False)
def root():
    """Коротка інформація про сервіс (щоб у браузері було видно, що API працює)."""
    return {"service": "Wallet API", "docs": "/docs"}
