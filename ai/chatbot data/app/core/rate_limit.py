from collections import defaultdict, deque
import threading
import time

from app.core.config import settings
from app.core.error_handler import ApiError


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding window rate limiter."""

    def __init__(self, max_requests: int = settings.CHAT_RATE_LIMIT_PER_MINUTE, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                raise ApiError(
                    429,
                    "RATE_LIMIT_EXCEEDED",
                    "Too many chat requests in a short period.",
                    "Wait a few seconds and try sending your message again.",
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


chat_rate_limiter = SlidingWindowRateLimiter()
