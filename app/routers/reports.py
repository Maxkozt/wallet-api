"""Звіти у гривнях і конвертація валют за поточним курсом НБУ."""
import datetime as dt
import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.nbu import get_rate, get_rates
from app.routers.expenses import check_period, get_expense_or_404
from app.routers.rates import rates_meta

router = APIRouter(tags=["Звіти та конвертація"])


def period_filter(date_from: Optional[dt.date], date_to: Optional[dt.date]):
    """Будує частину SQL "WHERE ..." для періоду та список параметрів до неї."""
    conditions = []
    params = []
    if date_from:
        conditions.append("e.date >= ?")
        params.append(date_from.isoformat())
    if date_to:
        conditions.append("e.date <= ?")
        params.append(date_to.isoformat())
    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    return where, params


def rate_or_error(rates_info: dict, code: str) -> float:
    """Курс валюти до гривні; якщо такої валюти в НБУ немає — 404."""
    rate = get_rate(rates_info, code)
    if rate is None:
        raise HTTPException(status_code=404, detail=f"Валюти {code.upper()} немає в курсах НБУ")
    return rate


@router.get("/reports/summary", summary="Сума витрат у гривнях за період, по категоріях")
def report_summary(
    date_from: Optional[dt.date] = Query(None, description="Від дати (включно)"),
    date_to: Optional[dt.date] = Query(None, description="До дати (включно)"),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Кожну витрату перераховуємо в гривні за поточним курсом НБУ і сумуємо по категоріях."""
    check_period(date_from, date_to)
    where, params = period_filter(date_from, date_to)
    rows = conn.execute(
        "SELECT e.amount, e.currency, e.category_id, c.name AS category_name "
        "FROM expenses e JOIN categories c ON c.id = e.category_id" + where,
        params,
    ).fetchall()
    info = get_rates(conn)

    total_uah = 0.0
    by_category = {}  # category_id -> підсумок по категорії
    for row in rows:
        amount_uah = row["amount"] * rate_or_error(info, row["currency"])
        total_uah += amount_uah
        item = by_category.setdefault(
            row["category_id"],
            {"category_id": row["category_id"], "category_name": row["category_name"], "count": 0, "total_uah": 0.0},
        )
        item["count"] += 1
        item["total_uah"] += amount_uah

    categories = sorted(by_category.values(), key=lambda item: item["total_uah"], reverse=True)
    for item in categories:
        item["share_percent"] = round(item["total_uah"] / total_uah * 100, 1) if total_uah else 0.0
        item["total_uah"] = round(item["total_uah"], 2)

    return {
        "date_from": date_from,
        "date_to": date_to,
        "expenses_count": len(rows),
        "total_uah": round(total_uah, 2),
        "by_category": categories,
        "rates": rates_meta(info),
    }


@router.get("/reports/by-currency", summary="Суми витрат у розрізі валют")
def report_by_currency(
    date_from: Optional[dt.date] = Query(None, description="Від дати (включно)"),
    date_to: Optional[dt.date] = Query(None, description="До дати (включно)"),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Скільки витрачено в кожній валюті (в оригіналі) і скільки це в гривнях."""
    check_period(date_from, date_to)
    where, params = period_filter(date_from, date_to)
    rows = conn.execute(
        "SELECT e.currency, COUNT(*) AS count, SUM(e.amount) AS total FROM expenses e"
        + where
        + " GROUP BY e.currency ORDER BY e.currency",
        params,
    ).fetchall()
    info = get_rates(conn)

    currencies = []
    total_uah = 0.0
    for row in rows:
        rate = rate_or_error(info, row["currency"])
        amount_uah = row["total"] * rate
        total_uah += amount_uah
        currencies.append(
            {
                "currency": row["currency"],
                "count": row["count"],
                "total": round(row["total"], 2),
                "rate": rate,
                "total_uah": round(amount_uah, 2),
            }
        )

    return {
        "date_from": date_from,
        "date_to": date_to,
        "currencies": currencies,
        "total_uah": round(total_uah, 2),
        "rates": rates_meta(info),
    }


@router.get("/convert", summary="Конвертація суми між валютами за курсом НБУ")
def convert(
    amount: float = Query(..., gt=0, description="Сума, більше 0", examples=[100]),
    from_currency: str = Query(..., alias="from", min_length=3, max_length=3, description="З валюти, напр. USD"),
    to_currency: str = Query(..., alias="to", min_length=3, max_length=3, description="У валюту, напр. EUR"),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Через гривню: сума × курс(from) ÷ курс(to). Наприклад, USD → EUR."""
    info = get_rates(conn)
    source = from_currency.upper()
    target = to_currency.upper()
    rate_from = rate_or_error(info, source)
    rate_to = rate_or_error(info, target)
    result = amount * rate_from / rate_to
    return {
        "amount": amount,
        "from": source,
        "to": target,
        "result": round(result, 2),
        "rate": round(rate_from / rate_to, 6),  # скільки одиниць "to" за 1 одиницю "from"
        "rates": rates_meta(info),
    }


@router.get("/expenses/{expense_id}/in-uah", summary="Витрата, перерахована в гривні")
def expense_in_uah(expense_id: int, conn: sqlite3.Connection = Depends(get_db)):
    expense = get_expense_or_404(conn, expense_id)
    info = get_rates(conn)
    rate = rate_or_error(info, expense["currency"])
    return {
        **expense,
        "rate": rate,
        "amount_uah": round(expense["amount"] * rate, 2),
        "rates": rates_meta(info),
    }
