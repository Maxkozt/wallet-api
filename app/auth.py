"""Автентифікація за API-ключем у заголовку X-API-Key.

У базі зберігаємо НЕ сам ключ, а його SHA-256 хеш. Коли приходить запит,
ми хешуємо ключ із заголовка і шукаємо такий хеш у таблиці api_keys.
"""
import hashlib
from typing import Optional

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from app.database import get_connection

# Описуємо заголовок X-API-Key. Завдяки цьому у Swagger з'являється кнопка "Authorize".
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,  # помилку 401 повертаємо самі, з власним текстом
    description="Ваш API-ключ. Створюється скриптом scripts/create_key.py",
)


def hash_key(key: str) -> str:
    """SHA-256 хеш ключа у вигляді 64 шістнадцяткових символів."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def require_api_key(request: Request, api_key: Optional[str] = Security(api_key_header)) -> dict:
    """Пропускає запит далі лише з правильним активним ключем, інакше — 401."""
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Потрібен API-ключ у заголовку X-API-Key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    conn = get_connection()
    row = conn.execute(
        "SELECT id, name FROM api_keys WHERE key_hash = ? AND is_active = 1",
        (hash_key(api_key),),
    ).fetchone()
    conn.close()

    if row is None:
        raise HTTPException(
            status_code=401,
            detail="Неправильний або вимкнений API-ключ",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    # Запам'ятовуємо назву ключа для журналу запитів (сам ключ нікуди не пишемо)
    request.state.key_name = row["name"]
    return {"id": row["id"], "name": row["name"]}
