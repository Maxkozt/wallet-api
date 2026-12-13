import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException

from app.auth import require_api_key
from app.config import RATE_LIMIT_PER_MINUTE

WINDOW_SECONDS = 60

_requests = defaultdict(deque)
_lock = threading.Lock()


def check_rate_limit(api_key: dict = Depends(require_api_key)) -> dict:
    now = time.monotonic()
    with _lock:
        times = _requests[api_key["id"]]
        while times and now - times[0] >= WINDOW_SECONDS:
            times.popleft()

        if len(times) >= RATE_LIMIT_PER_MINUTE:
            retry_after = int(WINDOW_SECONDS - (now - times[0])) + 1
            raise HTTPException(
                status_code=429,
                detail=f"Перевищено ліміт: {RATE_LIMIT_PER_MINUTE} запитів за хвилину. "
                f"Спробуйте через {retry_after} с.",
                headers={"Retry-After": str(retry_after)},
            )
        times.append(now)
    return api_key
