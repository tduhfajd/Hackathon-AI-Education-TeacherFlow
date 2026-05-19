"""Fake LLM client for offline development and deterministic tests.

Day 0 artifact. Implements the same `call(schema=...)` interface that the
real GigaChat client will expose later (see plan §1.2). Returns canned
fixtures keyed by (prompt_name, fixture_id) — no network, no GigaChat key
required.

Four backends, switched via `LLM_BACKEND` env (plan D11):

  fake        — deterministic stub from `apps/api/prompts/fixtures/`
                (this file). No network. Default for unit tests.
  recorded    — replay from `tests/cassettes/{prompt}__{fixture}.json`,
                recorded by `scripts/regen_goldset.py`. Used by goldset
                tests when no live API is available but we want the real
                prompt → real response shape.
  closerouter — OpenAI-compatible call to api.closerouter.dev/v1. Used as
                dev backend on Days 3-7 (Claude Sonnet 4.5 by default —
                see plan D11). Needs CLOSEROUTER_API_KEY env.
  gigachat    — live GigaChat-2 Max call (production). Day 1+ work; needs
                GIGACHAT_API_KEY env.

The fake/recorded backends have ONE rule: given the same (prompt,
fixture) pair, they ALWAYS return the same response. No randomness. No
clock-dependent output. This is what makes `pytest -m fast` reliable.

The closerouter/gigachat backends are LIVE — Day 1+ work implements them
with retry-on-validation, semaphore, and per-request budget per plan §1.2.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "prompts" / "fixtures"
CASSETTES_DIR = Path(__file__).resolve().parents[3] / "tests" / "cassettes"

_VALID_BACKENDS = {"fake", "recorded", "closerouter", "gigachat"}


class LLMError(RuntimeError):
    """Raised when the LLM call fails OR the response fails schema validation."""


class FakeLLMClient:
    """In-memory LLM stub with live-backend escape hatches.

    Lookup order:
      1. `LLM_BACKEND=fake`        → load `prompts/fixtures/{prompt}/{fixture}.json`
      2. `LLM_BACKEND=recorded`    → load `tests/cassettes/{prompt}__{fixture}.json`
      3. `LLM_BACKEND=closerouter` → NotImplementedError (Day 1+ — see plan D11)
      4. `LLM_BACKEND=gigachat`    → NotImplementedError (Day 1+ — see plan D10)

    The `call(...)` signature matches what the real client will expose, so
    Day-1 code that does `client.call(schema=Profile, prompt="analyzer", fixture_id="m01")`
    keeps working when the backend swap happens.
    """

    def __init__(self, backend: str | None = None) -> None:
        self.backend = backend or os.environ.get("LLM_BACKEND", "fake")
        if self.backend not in _VALID_BACKENDS:
            raise ValueError(
                f"LLM_BACKEND must be one of {sorted(_VALID_BACKENDS)}, got {self.backend!r}"
            )

    def call(
        self,
        *,
        prompt: str,
        fixture_id: str,
        schema: type[T],
        retry_on_validation_error: bool = True,
    ) -> T:
        """Resolve a fixture/cassette and validate against the Pydantic schema.

        `retry_on_validation_error` is honored only by live backends
        (closerouter, gigachat); fake/recorded responses are static, so
        retrying makes no sense.
        """
        raw = self._load_raw(prompt=prompt, fixture_id=fixture_id)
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
        elif self.backend == "closerouter":
            raise NotImplementedError(
                "closerouter backend not wired yet — Day 1+ work. See plan D11. "
                "Needs CLOSEROUTER_API_KEY and OpenAI-compatible chat/completions call "
                "to https://api.closerouter.dev/v1 with model=claude-sonnet-4-5."
            )
        elif self.backend == "gigachat":
            raise NotImplementedError(
                "gigachat backend not wired yet — Day 1+ work. See plan D10. "
                "Needs GIGACHAT_API_KEY, OAuth2 token exchange, and "
                "GigaChat-2 Max for analyzer/judges/repair, "
                "GigaChat-2 Lite + Embeddings for semantic dedup."
            )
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
    """Singleton-friendly helper. Read at call sites:

        from apps.api.llm.fake_client import get_client
        client = get_client()
        result = client.call(prompt="analyzer", fixture_id="m01", schema=Profile)
    """
    return FakeLLMClient()
