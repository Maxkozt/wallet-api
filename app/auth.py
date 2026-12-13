import hashlib
from typing import Optional

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from app.database import get_connection

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="Ваш API-ключ. Створюється скриптом scripts/create_key.py",
)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def require_api_key(request: Request, api_key: Optional[str] = Security(api_key_header)) -> dict:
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
    request.state.key_name = row["name"]
    return {"id": row["id"], "name": row["name"]}
