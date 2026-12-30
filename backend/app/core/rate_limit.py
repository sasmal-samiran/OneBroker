import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock

from fastapi import HTTPException, Request, status

_buckets: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def rate_limit(max_requests: int, window_seconds: int) -> Callable[[Request], None]:
    """Simple per-client sliding-window limiter (use Redis when scaling horizontally)."""

    def _check(request: Request) -> None:
        client_host = request.client.host if request.client else "unknown"
        key = f"{request.url.path}:{client_host}"
        now = time.monotonic()
        cutoff = now - window_seconds

        with _lock:
            bucket = _buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please try again later.",
                )
            bucket.append(now)

    return _check
