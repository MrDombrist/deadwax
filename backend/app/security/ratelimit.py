"""Sliding window rate limit per client ip and bucket

Lives in process memory. On serverless every warm instance has its own window, so
this is the first line only: account lockout for logins is stored in the database
and works across instances
"""

import ipaddress
import time
from collections import OrderedDict, deque

from fastapi import Depends, Request

from app.core.config import get_settings
from app.core.errors import TooManyRequests


class SlidingWindow:
    def __init__(self, max_keys: int = 50_000) -> None:
        self.max_keys = max_keys
        self.hits: OrderedDict[str, deque[float]] = OrderedDict()

    def hit(self, key: str, limit: int, window: float = 60.0) -> int | None:
        """Count one request. Returns seconds to wait when over the limit, else None"""
        now = time.monotonic()
        q = self.hits.get(key)
        if q is None:
            q = self.hits[key] = deque()
            if len(self.hits) > self.max_keys:
                self.hits.popitem(last=False)  # forget the longest quiet client
        else:
            self.hits.move_to_end(key)
        while q and q[0] <= now - window:
            q.popleft()
        if len(q) >= limit:
            return int(q[0] + window - now) + 1
        q.append(now)
        return None

    def reset(self) -> None:
        self.hits.clear()


limiter = SlidingWindow()


def client_ip(request: Request) -> str | None:
    raw = None
    if get_settings().trust_proxy:
        raw = request.headers.get("x-real-ip") or (
            request.headers.get("x-forwarded-for", "").split(",")[0].strip() or None
        )
    if raw is None and request.client:
        raw = request.client.host
    try:
        return str(ipaddress.ip_address(raw)) if raw else None
    except ValueError:
        return None


def rate_limit(bucket: str, per_min: int | None = None):
    async def check(request: Request) -> None:
        limit = per_min or get_settings().default_rate_limit_per_min
        retry = limiter.hit(f"{bucket}:{client_ip(request) or 'unknown'}", limit)
        if retry:
            raise TooManyRequests("Too many requests, try again a bit later", retry)

    return Depends(check)
