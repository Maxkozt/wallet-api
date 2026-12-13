"""Журнал запитів: хто (ключ замаскований), коли, метод, ендпоінт, статус.

Кожен запит записується у два місця:
- таблиця request_log у базі (зручно дивитись у DB Browser for SQLite);
- текстовий файл logs/requests.log (і в консоль / journalctl).
"""
import logging
from typing import Optional

from fastapi import FastAPI, Request

from app.config import BASE_DIR
from app.database import get_connection, now_iso

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger("wallet.requests")
logger.setLevel(logging.INFO)
if not logger.handlers:
    file_handler = logging.FileHandler(LOG_DIR / "requests.log", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(file_handler)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("REQUEST %(message)s"))
    logger.addHandler(console_handler)
    logger.propagate = False

# Технічні адреси Swagger не засмічують журнал
SKIP_PATHS = {"/docs", "/openapi.json", "/docs/oauth2-redirect", "/favicon.ico"}


def mask_key(key: Optional[str]) -> str:
    """Показуємо лише перші 6 символів ключа: wk_AbC****. Без ключа — "-"."""
    if not key:
        return "-"
    return key[:6] + "****"


def write_log(request: Request, status_code: int) -> None:
    key_masked = mask_key(request.headers.get("X-API-Key"))
    key_name = getattr(request.state, "key_name", None)  # заповнює auth.py, якщо ключ правильний
    time_str = now_iso()

    conn = get_connection()
    conn.execute(
        "INSERT INTO request_log (key_name, key_masked, time, method, path, status_code) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (key_name, key_masked, time_str, request.method, request.url.path, status_code),
    )
    conn.commit()
    conn.close()

    logger.info(
        "%s | key=%s (%s) | %s %s | %s",
        time_str, key_masked, key_name or "-", request.method, request.url.path, status_code,
    )


def add_request_logging(app: FastAPI) -> None:
    """Підключає до застосунку "проміжний шар" (middleware), який бачить кожен запит."""

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        if request.url.path in SKIP_PATHS:
            return await call_next(request)
        try:
            response = await call_next(request)  # передаємо запит далі, до ендпоінта
        except Exception:
            write_log(request, 500)  # навіть якщо щось впало — запит потрапить у журнал
            raise
        write_log(request, response.status_code)
        return response
