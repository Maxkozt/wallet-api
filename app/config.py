"""Налаштування застосунку. Значення беремо з файлу .env (якщо він є)."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Коренева папка проєкту (там, де лежать app/, scripts/, .env)
BASE_DIR = Path(__file__).resolve().parent.parent

# Читаємо змінні з .env у змінні середовища
load_dotenv(BASE_DIR / ".env")

# Статична версія API (показується в /version і в Swagger)
APP_VERSION = "1.0.0"

# Файл бази даних SQLite. За замовчуванням — wallet.db у корені проєкту.
DB_PATH = os.getenv("DB_PATH") or str(BASE_DIR / "wallet.db")
