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
    init_db()
    yield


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

protected = [Depends(check_rate_limit)]

app.include_router(categories.router, dependencies=protected)
app.include_router(expenses.router, dependencies=protected)
app.include_router(rates.router, dependencies=protected)
app.include_router(reports.router, dependencies=protected)

app.include_router(service.router)

add_request_logging(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["X-API-Key", "Content-Type"],
)


@app.exception_handler(RatesUnavailable)
async def rates_unavailable_handler(request: Request, exc: RatesUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def root():
    return {"service": "Wallet API", "docs": "/docs"}
