"""Службові ендпоінти: /version, /health і /about. Вони публічні — ключ не потрібен."""
import sqlite3
import subprocess

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import APP_VERSION, AUTHOR_GROUP, AUTHOR_NAME, BASE_DIR
from app.database import get_connection, now_iso

router = APIRouter(tags=["Службові"])


def detect_git_commit() -> str:
    """Автоматично дізнаємось хеш поточного коміту командою `git rev-parse HEAD`."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=BASE_DIR,  # виконуємо в папці проєкту, де лежить .git
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"  # git не встановлено або папка не є git-репозиторієм


# Визначаємо один раз під час запуску сервера: це хеш коду, який зараз реально працює
GIT_COMMIT = detect_git_commit()
STARTED_AT = now_iso()


@router.get("/version", summary="Версія API і git-хеш коміту")
def version():
    return {
        "version": APP_VERSION,
        "git_commit": GIT_COMMIT,
        "git_commit_short": GIT_COMMIT[:7],
        "started_at": STARTED_AT,
    }


@router.get("/health", summary="Чи працює сервіс")
def health():
    """Перевіряємо, що сервер відповідає і база даних доступна."""
    try:
        conn = get_connection()
        conn.execute("SELECT COUNT(*) FROM categories").fetchone()
        conn.close()
        database = "ok"
    except sqlite3.Error:
        database = "error"

    status_code = 200 if database == "ok" else 503
    return JSONResponse(
        status_code=status_code,
        content={"status": "ok" if database == "ok" else "error", "database": database, "time": now_iso()},
    )


@router.get("/about", summary="Автор роботи: ім'я та група")
def about():
    return {
        "author": AUTHOR_NAME,
        "group": AUTHOR_GROUP,
        "project": "Wallet API — гаманець витрат з курсами НБУ",
    }
