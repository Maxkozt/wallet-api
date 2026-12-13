"""Перевірка ліміту запитів: надсилає 65 запитів поспіль і показує статуси.

Запуск (ключ — у змінній середовища або аргументом):
    python scripts/test_rate_limit.py <ВАШ_КЛЮЧ>
    python scripts/test_rate_limit.py <ВАШ_КЛЮЧ> https://api.example.com

Очікуємо: перші 60 відповідей — 200, далі — 429.
(Якщо цим ключем уже робили запити протягом останньої хвилини, 429 з'явиться раніше.)
"""
import os
import sys
from collections import Counter

import httpx

TOTAL_REQUESTS = 65


def main() -> None:
    key = sys.argv[1] if len(sys.argv) > 1 else os.getenv("WALLET_API_KEY")
    base_url = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8000"
    if not key:
        print("Передайте ключ: python scripts/test_rate_limit.py <ВАШ_КЛЮЧ> [адреса API]")
        sys.exit(1)

    print(f"Надсилаю {TOTAL_REQUESTS} запитів GET {base_url}/categories (ключ {key[:6]}****)")
    statuses = Counter()
    with httpx.Client(base_url=base_url, headers={"X-API-Key": key}, timeout=10) as client:
        for number in range(1, TOTAL_REQUESTS + 1):
            response = client.get("/categories")
            statuses[response.status_code] += 1
            line = f"{number:>3}: HTTP {response.status_code}"
            if response.status_code == 429:
                line += f"  {response.json()['detail']}  (Retry-After: {response.headers.get('Retry-After')})"
            print(line)

    print()
    print("Підсумок:", ", ".join(f"HTTP {code} — {count} шт." for code, count in sorted(statuses.items())))


if __name__ == "__main__":
    main()
