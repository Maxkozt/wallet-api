"""Робота з базою даних SQLite: підключення, створення таблиць, початкові дані."""
import sqlite3
from datetime import date, datetime, timedelta

from app.config import DB_PATH

# Опис усіх таблиць. "IF NOT EXISTS" — таблиця створюється лише один раз.
SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    amount       REAL    NOT NULL CHECK (amount > 0),
    currency     TEXT    NOT NULL,
    category_id  INTEGER NOT NULL REFERENCES categories(id),
    description  TEXT    NOT NULL DEFAULT '',
    date         TEXT    NOT NULL,
    created_at   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS rates (
    currency_code  TEXT NOT NULL,
    name           TEXT NOT NULL DEFAULT '',
    rate           REAL NOT NULL,
    rate_date      TEXT NOT NULL,
    fetched_at     TEXT NOT NULL,
    PRIMARY KEY (currency_code, rate_date)
);

CREATE TABLE IF NOT EXISTS api_keys (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    key_hash    TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS request_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    key_name     TEXT,
    key_masked   TEXT,
    time         TEXT    NOT NULL,
    method       TEXT    NOT NULL,
    path         TEXT    NOT NULL,
    status_code  INTEGER NOT NULL
);
"""


def now_iso() -> str:
    """Поточний час у форматі ISO, наприклад 2026-12-13T16:40:00+02:00."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def get_connection() -> sqlite3.Connection:
    """Відкриває підключення до бази."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # рядок можна читати як словник: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # вмикаємо перевірку зв'язків між таблицями
    return conn


def get_db():
    """Залежність FastAPI: дає підключення на час одного запиту і потім закриває його."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Створює таблиці і, якщо база порожня, додає початкові дані."""
    conn = get_connection()
    conn.executescript(SCHEMA)
    categories_count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if categories_count == 0:
        _add_initial_data(conn)
    conn.commit()
    conn.close()


def _add_initial_data(conn: sqlite3.Connection) -> None:
    """Початкові категорії та кілька витрат у різних валютах."""
    now = now_iso()
    category_ids = {}
    for name in ["Їжа", "Транспорт", "Житло", "Розваги"]:
        cursor = conn.execute(
            "INSERT INTO categories (name, created_at) VALUES (?, ?)", (name, now)
        )
        category_ids[name] = cursor.lastrowid

    today = date.today()
    # (сума, валюта, категорія, опис, скільки днів тому)
    expenses = [
        (245.80, "UAH", "Їжа", "Продукти в супермаркеті", 1),
        (30.00, "UAH", "Транспорт", "Проїзд у трамваї", 2),
        (15.99, "USD", "Розваги", "Підписка на стрімінг", 4),
        (12.50, "EUR", "Їжа", "Кава і круасан у Кракові", 9),
        (45.00, "PLN", "Транспорт", "Автобус Перемишль — Краків", 9),
        (6500.00, "UAH", "Житло", "Оренда кімнати", 12),
        (20.00, "USD", "Розваги", "Квиток на концерт", 20),
    ]
    for amount, currency, category, description, days_ago in expenses:
        conn.execute(
            "INSERT INTO expenses (amount, currency, category_id, description, date, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                amount,
                currency,
                category_ids[category],
                description,
                (today - timedelta(days=days_ago)).isoformat(),
                now,
            ),
        )
