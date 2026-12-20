from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, status

from app.core.config import get_settings


class HybridRateLimiter:
    """
    Sliding-window rate limiter.
    Uses Redis when REDIS_URL is configured and reachable; otherwise falls back to
    thread-safe in-memory buckets for zero-Docker local development and testing.
    """

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._redis = None
        self._redis_checked = False

    def _get_redis(self):
        if self._redis_checked:
            return self._redis
        self._redis_checked = True
        url = get_settings().REDIS_URL
        if not url:
            return None
        try:
            import redis  # type: ignore

            client = redis.from_url(url, socket_connect_timeout=1.0, socket_timeout=1.0)
            client.ping()
            self._redis = client
        except Exception:
            self._redis = None
        return self._redis

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        r = self._get_redis()
        if r is not None:
            now_ms = int(time.time() * 1000)
            rk = f"mb:rl:{key}"
            pipe = r.pipeline()
            pipe.zremrangebyscore(rk, 0, now_ms - window_seconds * 1000)
            pipe.zadd(rk, {str(now_ms): now_ms})
            pipe.zcard(rk)
            pipe.expire(rk, window_seconds + 5)
            _, _, count, _ = pipe.execute()
            if count > max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before retrying.",
                    headers={"Retry-After": str(window_seconds)},
                )
            return

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before retrying.",
                    headers={"Retry-After": str(window_seconds)},
                )
            dq.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = HybridRateLimiter()
