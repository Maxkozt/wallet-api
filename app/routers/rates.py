"""Ендпоінти з курсами валют НБУ."""
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Path

from app.database import get_db
from app.nbu import get_rate, get_rates

router = APIRouter(prefix="/rates", tags=["Курси НБУ"])


def rates_meta(info: dict) -> dict:
    """Службова інформація про курси: дата, звідки взяті, чи застарілі."""
    meta = {
        "rate_date": info["rate_date"],
        "source": info["source"],  # "nbu" — щойно з НБУ, "cache" — з нашої бази
        "stale": info["stale"],  # True — НБУ недоступний, курси можуть бути застарілими
        "fetched_at": info["fetched_at"],
    }
    if info["stale"]:
        meta["warning"] = "НБУ зараз недоступний, показано останні збережені курси"
    return meta


@router.get("", summary="Усі курси НБУ на сьогодні")
def list_rates(conn: sqlite3.Connection = Depends(get_db)):
    """Скільки гривень коштує 1 одиниця кожної валюти за офіційним курсом НБУ."""
    info = get_rates(conn)
    rates = [
        {"currency_code": code, "name": item["name"], "rate": item["rate"]}
        for code, item in info["rates"].items()
    ]
    return {**rates_meta(info), "base": "UAH", "count": len(rates), "rates": rates}


@router.get("/{code}", summary="Курс однієї валюти")
def get_one_rate(
    code: str = Path(..., min_length=3, max_length=3, description="Код валюти, напр. USD"),
    conn: sqlite3.Connection = Depends(get_db),
):
    info = get_rates(conn)
    code = code.upper()
    rate = get_rate(info, code)
    if rate is None:
        raise HTTPException(status_code=404, detail=f"Валюти {code} немає в курсах НБУ")
    name = "Українська гривня" if code == "UAH" else info["rates"][code]["name"]
    return {"currency_code": code, "name": name, "rate": rate, "base": "UAH", **rates_meta(info)}
