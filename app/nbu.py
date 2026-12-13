import logging
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

import httpx

from app.config import NBU_TIMEOUT, NBU_URL, RATES_CACHE_MINUTES
from app.database import now_iso

logger = logging.getLogger("wallet.nbu")


class RatesUnavailable(Exception):
    pass


def fetch_from_nbu() -> list:
    response = httpx.get(NBU_URL, timeout=NBU_TIMEOUT)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, list) or not data:
        raise ValueError("НБУ повернув порожню або неочікувану відповідь")

    rates = []
    for item in data:
        rate = item.get("rate_per_unit") or item.get("rate")
        if not item.get("cc") or not rate:
            continue
        rate_date = datetime.strptime(item["exchangedate"], "%d.%m.%Y").date().isoformat()
        rates.append(
            {"code": item["cc"], "name": item.get("txt", ""), "rate": float(rate), "rate_date": rate_date}
        )
    if not rates:
        raise ValueError("У відповіді НБУ немає жодного курсу")
    return rates


def save_rates(conn: sqlite3.Connection, rates: list) -> None:
    fetched_at = now_iso()
    for r in rates:
        conn.execute(
            "INSERT OR REPLACE INTO rates (currency_code, name, rate, rate_date, fetched_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (r["code"], r["name"], r["rate"], r["rate_date"], fetched_at),
        )
    conn.commit()


def load_latest_rates(conn: sqlite3.Connection) -> Optional[dict]:
    latest_date = conn.execute("SELECT MAX(rate_date) FROM rates").fetchone()[0]
    if latest_date is None:
        return None
    rows = conn.execute(
        "SELECT currency_code, name, rate, fetched_at FROM rates WHERE rate_date = ? "
        "ORDER BY currency_code",
        (latest_date,),
    ).fetchall()
    return {
        "rate_date": latest_date,
        "fetched_at": max(row["fetched_at"] for row in rows),
        "rates": {row["currency_code"]: {"name": row["name"], "rate": row["rate"]} for row in rows},
    }


def is_fresh(fetched_at: str) -> bool:
    age = datetime.now().astimezone() - datetime.fromisoformat(fetched_at)
    return age < timedelta(minutes=RATES_CACHE_MINUTES)


def get_rates(conn: sqlite3.Connection) -> dict:
    cached = load_latest_rates(conn)
    if cached and is_fresh(cached["fetched_at"]):
        return {**cached, "source": "cache", "stale": False}

    try:
        fresh = fetch_from_nbu()
    except Exception as error:
        logger.warning("НБУ недоступний: %s", error)
        if cached:
            return {**cached, "source": "cache", "stale": True}
        raise RatesUnavailable(
            "Курси НБУ зараз недоступні, а збережених курсів ще немає. Спробуйте пізніше."
        )

    save_rates(conn, fresh)
    return {**load_latest_rates(conn), "source": "nbu", "stale": False}


def get_rate(rates_info: dict, code: str) -> Optional[float]:
    code = code.upper()
    if code == "UAH":
        return 1.0
    item = rates_info["rates"].get(code)
    return item["rate"] if item else None
