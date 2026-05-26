"""In-process rate limits — plan §4 (MVP; shared store при масштабировании — см. roadmap).

- 20 generation calls / hour / user (``POST /variant_sets`` and regenerate).
- 100 API requests / minute / client IP (middleware).

Counters live in memory; reset on process restart. Tests call ``reset()`` to
clear state.
"""

from __future__ import annotations

import time
from collections import defaultdict
from collections.abc import Callable

from fastapi import HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from apps.api.config import get_settings

_GENERATE_HITS: dict[int, list[float]] = defaultdict(list)
_API_HITS: dict[str, list[float]] = defaultdict(list)

_EXEMPT_PATH_PREFIXES = ("/healthz", "/readyz")


class _WindowCounter:
    def __init__(self, limit: int, window_seconds: float) -> None:
        self._limit = limit
        self._window = window_seconds

    def check(self, key: str | int, store: dict) -> None:
        now = time.monotonic()
        cutoff = now - self._window
        bucket = [t for t in store.get(key, []) if t > cutoff]
        store[key] = bucket
        if len(store[key]) >= self._limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="rate limit exceeded",
                headers={"Retry-After": str(int(self._window))},
            )
        store[key].append(now)


def _generate_counter() -> _WindowCounter:
    settings = get_settings()
    return _WindowCounter(settings.rate_limit_generate_per_hour, 3600.0)


def _api_counter() -> _WindowCounter:
    settings = get_settings()
    return _WindowCounter(settings.rate_limit_api_per_minute, 60.0)


def enforce_generate_limit(user_id: int) -> None:
    """Call before spawning a new generation or regenerate job."""
    if not get_settings().rate_limit_enabled:
        return
    _generate_counter().check(user_id, _GENERATE_HITS)


def reset() -> None:
    """Clear counters — for tests only."""
    _GENERATE_HITS.clear()
    _API_HITS.clear()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client is not None:
        return request.client.host
    return "unknown"


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if not get_settings().rate_limit_enabled:
            return await call_next(request)
        if any(path.startswith(prefix) for prefix in _EXEMPT_PATH_PREFIXES):
            return await call_next(request)

        try:
            _api_counter().check(client_ip(request), _API_HITS)
        except HTTPException as exc:
            return Response(
                content='{"detail":"rate limit exceeded"}',
                status_code=exc.status_code,
                media_type="application/json",
                headers=exc.headers,
            )

        return await call_next(request)
