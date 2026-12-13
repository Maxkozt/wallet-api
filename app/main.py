"""Головний файл: тут створюється застосунок FastAPI."""
from fastapi import FastAPI

from app.config import APP_VERSION

app = FastAPI(
    title="Wallet API — гаманець витрат з курсами НБУ",
    version=APP_VERSION,
    description="Курсова робота: облік витрат у різних валютах з перерахунком у гривні за курсом НБУ.",
)


@app.get("/", include_in_schema=False)
def root():
    """Коротка інформація про сервіс (щоб у браузері було видно, що API працює)."""
    return {"service": "Wallet API", "docs": "/docs"}
