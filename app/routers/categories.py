"""Ендпоінти для категорій витрат (CRUD)."""
import sqlite3
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response

from app.database import get_db, now_iso
from app.schemas import Category, CategoryIn

router = APIRouter(prefix="/categories", tags=["Категорії"])


def get_category_or_404(conn: sqlite3.Connection, category_id: int) -> dict:
    """Повертає категорію або помилку 404, якщо такої немає."""
    row = conn.execute(
        "SELECT id, name, created_at FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Категорію з id={category_id} не знайдено")
    return dict(row)


@router.get("", response_model=List[Category], summary="Список усіх категорій")
def list_categories(conn: sqlite3.Connection = Depends(get_db)):
    rows = conn.execute("SELECT id, name, created_at FROM categories ORDER BY id").fetchall()
    return [dict(row) for row in rows]


@router.post("", response_model=Category, status_code=201, summary="Створити категорію")
def create_category(data: CategoryIn, conn: sqlite3.Connection = Depends(get_db)):
    try:
        cursor = conn.execute(
            "INSERT INTO categories (name, created_at) VALUES (?, ?)", (data.name, now_iso())
        )
        conn.commit()
    except sqlite3.IntegrityError:  # спрацьовує обмеження UNIQUE на назву
        raise HTTPException(status_code=409, detail=f"Категорія «{data.name}» вже існує")
    return get_category_or_404(conn, cursor.lastrowid)


@router.put("/{category_id}", response_model=Category, summary="Перейменувати категорію")
def update_category(category_id: int, data: CategoryIn, conn: sqlite3.Connection = Depends(get_db)):
    get_category_or_404(conn, category_id)
    try:
        conn.execute("UPDATE categories SET name = ? WHERE id = ?", (data.name, category_id))
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail=f"Категорія «{data.name}» вже існує")
    return get_category_or_404(conn, category_id)


@router.delete("/{category_id}", status_code=204, summary="Видалити категорію")
def delete_category(category_id: int, conn: sqlite3.Connection = Depends(get_db)):
    get_category_or_404(conn, category_id)
    used = conn.execute(
        "SELECT COUNT(*) FROM expenses WHERE category_id = ?", (category_id,)
    ).fetchone()[0]
    if used > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Не можна видалити: у категорії є витрати ({used} шт.). "
            "Спочатку видаліть їх або перенесіть в іншу категорію.",
        )
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    return Response(status_code=204)
