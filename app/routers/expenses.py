"""Ендпоінти для витрат (CRUD + фільтри)."""
import datetime as dt
import sqlite3
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.database import get_db, now_iso
from app.schemas import Expense, ExpenseIn

router = APIRouter(prefix="/expenses", tags=["Витрати"])

# Спільна частина запиту: витрата + назва її категорії (JOIN двох таблиць)
SELECT_EXPENSES = """
    SELECT e.id, e.amount, e.currency, e.category_id, c.name AS category_name,
           e.description, e.date, e.created_at
    FROM expenses e
    JOIN categories c ON c.id = e.category_id
"""


def check_period(date_from: Optional[dt.date], date_to: Optional[dt.date]) -> None:
    """Початок періоду не може бути пізніше за кінець."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from не може бути пізніше за date_to")


def get_expense_or_404(conn: sqlite3.Connection, expense_id: int) -> dict:
    row = conn.execute(SELECT_EXPENSES + " WHERE e.id = ?", (expense_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Витрату з id={expense_id} не знайдено")
    return dict(row)


def check_category_exists(conn: sqlite3.Connection, category_id: int) -> None:
    row = conn.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=422, detail=f"Категорії з id={category_id} не існує")


@router.get("", response_model=List[Expense], summary="Список витрат з фільтрами")
def list_expenses(
    date_from: Optional[dt.date] = Query(None, description="Від дати (включно), РРРР-ММ-ДД"),
    date_to: Optional[dt.date] = Query(None, description="До дати (включно), РРРР-ММ-ДД"),
    category_id: Optional[int] = Query(None, description="Лише витрати цієї категорії"),
    currency: Optional[str] = Query(None, min_length=3, max_length=3, description="Код валюти, напр. USD"),
    conn: sqlite3.Connection = Depends(get_db),
):
    check_period(date_from, date_to)
    # Збираємо умови WHERE лише з тих фільтрів, які передав клієнт
    conditions = []
    params = []
    if date_from:
        conditions.append("e.date >= ?")
        params.append(date_from.isoformat())
    if date_to:
        conditions.append("e.date <= ?")
        params.append(date_to.isoformat())
    if category_id is not None:
        conditions.append("e.category_id = ?")
        params.append(category_id)
    if currency:
        conditions.append("e.currency = ?")
        params.append(currency.upper())

    sql = SELECT_EXPENSES
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY e.date DESC, e.id DESC"

    rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


@router.get("/{expense_id}", response_model=Expense, summary="Одна витрата за id")
def get_expense(expense_id: int, conn: sqlite3.Connection = Depends(get_db)):
    return get_expense_or_404(conn, expense_id)


@router.post("", response_model=Expense, status_code=201, summary="Додати витрату")
def create_expense(data: ExpenseIn, conn: sqlite3.Connection = Depends(get_db)):
    check_category_exists(conn, data.category_id)
    cursor = conn.execute(
        "INSERT INTO expenses (amount, currency, category_id, description, date, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            round(data.amount, 2),
            data.currency,
            data.category_id,
            data.description,
            data.date.isoformat(),
            now_iso(),
        ),
    )
    conn.commit()
    return get_expense_or_404(conn, cursor.lastrowid)


@router.put("/{expense_id}", response_model=Expense, summary="Змінити витрату")
def update_expense(expense_id: int, data: ExpenseIn, conn: sqlite3.Connection = Depends(get_db)):
    get_expense_or_404(conn, expense_id)
    check_category_exists(conn, data.category_id)
    conn.execute(
        "UPDATE expenses SET amount = ?, currency = ?, category_id = ?, description = ?, date = ? "
        "WHERE id = ?",
        (
            round(data.amount, 2),
            data.currency,
            data.category_id,
            data.description,
            data.date.isoformat(),
            expense_id,
        ),
    )
    conn.commit()
    return get_expense_or_404(conn, expense_id)


@router.delete("/{expense_id}", status_code=204, summary="Видалити витрату")
def delete_expense(expense_id: int, conn: sqlite3.Connection = Depends(get_db)):
    get_expense_or_404(conn, expense_id)
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    return Response(status_code=204)
