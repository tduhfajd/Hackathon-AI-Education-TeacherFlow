"""Backend dispatcher — turns `LLM_BACKEND` into a working client.

Single entry point for the pipeline (Day 2+) and tests:

    from apps.api.llm.dispatcher import get_client
    client = get_client()
    result = client.call(prompt="analyzer", fixture_id="m01", schema=Profile)

Dispatch table (CLAUDE.md):
    fake        → FakeLLMClient        offline, deterministic, default
    recorded    → RecordedLLMClient    cassette replay, no network
    gigachat    → GigaChatClient       production + CI + local dev with live key
"""

from __future__ import annotations

import os

from apps.api.llm.base import LLMClient, LLMError

_VALID_BACKENDS = {"fake", "recorded", "gigachat"}


def get_client(backend: str | None = None) -> LLMClient:
    backend = backend or os.environ.get("LLM_BACKEND", "fake")
    if backend not in _VALID_BACKENDS:
        raise LLMError(
            f"LLM_BACKEND must be one of {sorted(_VALID_BACKENDS)}, got {backend!r}"
        )

    if backend == "fake":
        from apps.api.llm.fake_client import FakeLLMClient

        return FakeLLMClient(backend="fake")
    if backend == "recorded":
        from apps.api.llm.recorded_client import RecordedLLMClient

        return RecordedLLMClient()
    if backend == "gigachat":
        from apps.api.llm.gigachat_client import GigaChatClient

        return GigaChatClient()

    raise LLMError(f"unhandled backend {backend!r}")  # pragma: no cover
