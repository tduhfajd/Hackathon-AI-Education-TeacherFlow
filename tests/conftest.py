"""Shared pytest configuration.

Jobs of this conftest:

1. Pin `LLM_BACKEND=fake` for tests by default. Tests that genuinely need a
   live backend should override via the `llm_backend` fixture or set the env
   themselves (and mark themselves `@pytest.mark.smoke` or skip when no key).
2. Make repo root importable so `from apps.api...` works without packaging.
3. Expose a `repo_root` fixture for filesystem assertions.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


@pytest.fixture(autouse=True)
def _default_llm_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default to LLM_BACKEND=fake unless the test explicitly overrides.

    Why autouse: a stray `LLM_BACKEND=gigachat` from a developer shell would
    otherwise turn `pytest -m fast` into a network-dependent run and break
    the <5s budget. Tests that need a live backend override via
    `monkeypatch.setenv` inside the test.

    Opt-in escape for goldset/antipattern runs: set `TF_ALLOW_LIVE_LLM=1`
    alongside `LLM_BACKEND=closerouter|gigachat` to bypass the pin. This is
    explicit acknowledgement that the run will spend money.
    """
    backend = os.environ.get("LLM_BACKEND")
    if backend in {"fake", "recorded"}:
        return
    if backend in {"closerouter", "gigachat"} and os.environ.get("TF_ALLOW_LIVE_LLM") == "1":
        return
    monkeypatch.setenv("LLM_BACKEND", "fake")


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT
