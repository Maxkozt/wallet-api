import sqlite3
import subprocess

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import APP_VERSION, AUTHOR_GROUP, AUTHOR_NAME, BASE_DIR
from app.database import get_connection, now_iso

router = APIRouter(tags=["Службові"])


def detect_git_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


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


@router.get(
    "/health",
    summary="Чи працює сервіс",
    description="Перевіряє, що сервер відповідає і база даних доступна.",
)
def health():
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
