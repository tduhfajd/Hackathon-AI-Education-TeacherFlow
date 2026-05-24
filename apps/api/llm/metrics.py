"""Per-pipeline LLM call accounting (plan P1-D).

Thread-safe counters reset at the start of each `run_pipeline` / regen job.
Incremented by every backend's `call()` (including validation retries).
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

_LOCK = threading.Lock()
_CALLS = 0
_SKIPPED = 0
_TOKENS = 0


@dataclass(frozen=True)
class LLMMetrics:
    calls_total: int
    calls_skipped: int
    tokens_total: int


def reset_llm_metrics() -> None:
    global _CALLS, _SKIPPED, _TOKENS
    with _LOCK:
        _CALLS = 0
        _SKIPPED = 0
        _TOKENS = 0


def record_llm_call(count: int = 1) -> None:
    global _CALLS
    if count <= 0:
        return
    with _LOCK:
        _CALLS += count


def record_llm_skipped(count: int = 1) -> None:
    global _SKIPPED
    if count <= 0:
        return
    with _LOCK:
        _SKIPPED += count


def record_llm_tokens(count: int) -> None:
    global _TOKENS
    if count <= 0:
        return
    with _LOCK:
        _TOKENS += count


def get_llm_metrics() -> LLMMetrics:
    with _LOCK:
        return LLMMetrics(
            calls_total=_CALLS,
            calls_skipped=_SKIPPED,
            tokens_total=_TOKENS,
        )
