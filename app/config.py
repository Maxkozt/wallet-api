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

# Автор роботи (показується в /about і на сторінці)
AUTHOR_NAME = "Козіцький Максим Олегович"
AUTHOR_GROUP = "КІСК-12"

# Файл бази даних SQLite. За замовчуванням — wallet.db у корені проєкту.
DB_PATH = os.getenv("DB_PATH") or str(BASE_DIR / "wallet.db")

# Відкрите API НБУ: офіційні курси валют на сьогодні у форматі JSON (ключ не потрібен).
# Для демонстрації "НБУ недоступний" можна вписати в .env неправильну адресу.
NBU_URL = os.getenv("NBU_URL") or "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
# Скільки секунд чекати відповідь НБУ
NBU_TIMEOUT = float(os.getenv("NBU_TIMEOUT") or 5)
# Скільки хвилин збережені курси вважаються свіжими (поки свіжі — НБУ не смикаємо)
RATES_CACHE_MINUTES = int(os.getenv("RATES_CACHE_MINUTES") or 60)

# Скільки запитів за хвилину дозволено одному API-ключу (понад ліміт → HTTP 429)
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE") or 60)
