import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

APP_VERSION = "1.0.0"

AUTHOR_NAME = "Козіцький Максим Олегович"
AUTHOR_GROUP = "КІСК-12"

DB_PATH = os.getenv("DB_PATH") or str(BASE_DIR / "wallet.db")

NBU_URL = os.getenv("NBU_URL") or "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
NBU_TIMEOUT = float(os.getenv("NBU_TIMEOUT") or 5)
RATES_CACHE_MINUTES = int(os.getenv("RATES_CACHE_MINUTES") or 60)

RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE") or 60)

DEFAULT_ORIGINS = (
    "http://localhost:5500,http://127.0.0.1:5500,"
    "https://maksym-kozitskyi.politechlinux.webuniverseua.com"
)
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in (os.getenv("ALLOWED_ORIGINS") or DEFAULT_ORIGINS).split(",")
    if origin.strip()
]
