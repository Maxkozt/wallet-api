"""Керування API-ключами.

Створити ключ:      python scripts/create_key.py "Мій ноутбук"
Список ключів:      python scripts/create_key.py --list
Вимкнути ключ:      python scripts/create_key.py --disable 2

Новий ключ показується ОДИН раз. У базу записується лише його SHA-256 хеш,
тому відновити загублений ключ неможливо — треба створити новий.
"""
import argparse
import secrets
import sys
from pathlib import Path

# Додаємо корінь проєкту в шлях пошуку модулів, щоб працював імпорт "app...."
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.auth import hash_key  # noqa: E402
from app.database import get_connection, init_db, now_iso  # noqa: E402


def create_key(name: str) -> None:
    key = "wk_" + secrets.token_urlsafe(32)  # випадковий, практично невгадуваний рядок
    conn = get_connection()
    conn.execute(
        "INSERT INTO api_keys (name, key_hash, created_at, is_active) VALUES (?, ?, ?, 1)",
        (name, hash_key(key), now_iso()),
    )
    conn.commit()
    conn.close()
    print(f"Створено ключ для «{name}»:")
    print()
    print(f"    {key}")
    print()
    print("Збережіть його зараз — більше він ніде не показується (у базі лише хеш).")


def list_keys() -> None:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, name, created_at, is_active FROM api_keys ORDER BY id"
    ).fetchall()
    conn.close()
    if not rows:
        print("Ключів ще немає.")
        return
    for row in rows:
        status = "активний" if row["is_active"] else "вимкнений"
        print(f"{row['id']:>3}  {row['name']:<25} {row['created_at']}  {status}")


def disable_key(key_id: int) -> None:
    conn = get_connection()
    cursor = conn.execute("UPDATE api_keys SET is_active = 0 WHERE id = ?", (key_id,))
    conn.commit()
    conn.close()
    print("Ключ вимкнено." if cursor.rowcount else f"Ключа з id={key_id} немає.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Керування API-ключами Wallet API")
    parser.add_argument("name", nargs="?", help="Назва нового ключа (для кого/чого він)")
    parser.add_argument("--list", action="store_true", help="Показати всі ключі (без самих ключів)")
    parser.add_argument("--disable", type=int, metavar="ID", help="Вимкнути ключ за id")
    args = parser.parse_args()

    init_db()  # на випадок, якщо сервер ще жодного разу не запускали

    if args.list:
        list_keys()
    elif args.disable is not None:
        disable_key(args.disable)
    elif args.name:
        create_key(args.name)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
