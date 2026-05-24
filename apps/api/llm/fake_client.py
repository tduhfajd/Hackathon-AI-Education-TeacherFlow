"""Fake LLM client for offline development and deterministic tests.

Day 0 artifact. Implements the same `call(schema=...)` interface that the
real GigaChat client exposes (see plan §1.2). Returns canned fixtures keyed
by (prompt_name, fixture_id) — no network, no GigaChat key required.

Backends, switched via `LLM_BACKEND` env:

  fake        — deterministic stub from `apps/api/prompts/fixtures/`
                (this file). No network. Default for unit tests.
  recorded    — replay from `tests/cassettes/{prompt}__{fixture}.json`,
                recorded by `scripts/regen_goldset.py`. Used by goldset
                tests when no live API is available but we want the real
                prompt → real response shape.
  gigachat    — live GigaChat Pro/Lite (production + local prompt iteration).
                Use `apps.api.llm.dispatcher.get_client()` for live calls.

The fake/recorded backends have ONE rule: given the same (prompt,
fixture) pair, they ALWAYS return the same response. No randomness. No
clock-dependent output. This is what makes `pytest -m fast` reliable.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from apps.api.llm.metrics import record_llm_call, record_llm_tokens

T = TypeVar("T", bound=BaseModel)

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "prompts" / "fixtures"
CASSETTES_DIR = Path(__file__).resolve().parents[3] / "tests" / "cassettes"

_VALID_BACKENDS = {"fake", "recorded", "gigachat"}


class LLMError(RuntimeError):
    """Raised when the LLM call fails OR the response fails schema validation."""


class FakeLLMClient:
    """In-memory LLM stub for fake/recorded backends only.

    For `LLM_BACKEND=gigachat`, use `apps.api.llm.dispatcher.get_client()`.
    """

    def __init__(self, backend: str | None = None) -> None:
        self.backend = backend or os.environ.get("LLM_BACKEND", "fake")
        if self.backend not in _VALID_BACKENDS:
            raise ValueError(
                f"LLM_BACKEND must be one of {sorted(_VALID_BACKENDS)}, got {self.backend!r}"
            )
        if self.backend == "gigachat":
            raise ValueError(
                "FakeLLMClient does not handle gigachat — use dispatcher.get_client()"
            )

    def call(
        self,
        *,
        prompt: str,
        fixture_id: str,
        schema: type[T],
        request_id: str | None = None,
        variables: dict[str, str] | None = None,
        retry_on_validation_error: bool = True,
    ) -> T:
        """Resolve a fixture/cassette and validate against the Pydantic schema."""
        del retry_on_validation_error, request_id, variables
        record_llm_call(1)
        # only live GigaChat client retries; variables unused in fixtures
        raw = self._load_raw(prompt=prompt, fixture_id=fixture_id)
        record_llm_tokens(max(32, len(json.dumps(raw, ensure_ascii=False)) // 4))
        try:
            return schema.model_validate(raw)
        except ValidationError as exc:
            raise LLMError(
                f"Fixture {prompt}/{fixture_id} failed schema validation for {schema.__name__}: {exc}"
            ) from exc

    def _load_raw(self, *, prompt: str, fixture_id: str) -> dict[str, Any]:
        if self.backend == "fake":
            path = FIXTURES_DIR / prompt / f"{fixture_id}.json"
        elif self.backend == "recorded":
            path = CASSETTES_DIR / f"{prompt}__{fixture_id}.json"
        else:  # pragma: no cover — guarded by __init__
            raise ValueError(f"unknown backend {self.backend!r}")

        if not path.exists():
            raise LLMError(
                f"Fixture missing for backend={self.backend} prompt={prompt} "
                f"fixture={fixture_id} (looked at {path})"
            )

        with path.open(encoding="utf-8") as fh:
            return json.load(fh)


def get_client() -> FakeLLMClient:
    """Helper for offline tests. Live backends: `dispatcher.get_client()`. """
    return FakeLLMClient()
