"""Rate limiter unit tests — Day 9."""

from __future__ import annotations

import pytest
from fastapi import HTTPException

from apps.api import ratelimit
from apps.api.ratelimit import _WindowCounter


@pytest.mark.fast
def test_window_counter_blocks_after_limit() -> None:
    counter = _WindowCounter(limit=2, window_seconds=60.0)
    store: dict[str, list[float]] = {}
    counter.check("k", store)
    counter.check("k", store)
    with pytest.raises(HTTPException) as exc:
        counter.check("k", store)
    assert exc.value.status_code == 429


@pytest.mark.fast
def test_enforce_generate_limit_respects_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_GENERATE_PER_HOUR", "1")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    from apps.api.config import get_settings

    get_settings.cache_clear()
    ratelimit.reset()

    ratelimit.enforce_generate_limit(42)
    with pytest.raises(HTTPException):
        ratelimit.enforce_generate_limit(42)

    ratelimit.reset()
    ratelimit.enforce_generate_limit(42)
