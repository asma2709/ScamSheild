"""Lightweight in-memory sliding-window rate limiter for auth and analysis endpoints."""
from __future__ import annotations

import os
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        if os.getenv("DISABLE_RATE_LIMIT") == "1":
            return
        now = time.monotonic()
        cutoff = now - self.window_seconds
        q = self._hits[key]
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.max_requests:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Too many requests. Please wait a moment and try again.",
            )
        q.append(now)


_auth_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60)
_analyze_limiter = SlidingWindowRateLimiter(max_requests=40, window_seconds=60)


def rate_limit_auth(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    _auth_limiter.check(f"auth:{ip}")


def rate_limit_analyze(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    _analyze_limiter.check(f"analyze:{ip}")
