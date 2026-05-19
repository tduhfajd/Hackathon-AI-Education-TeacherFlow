"""Fast smoke test — wired so `make test-fast` has something to run.

Asserts the Day 0 LLM backend dispatcher loads and that the fake backend
can validate the smoke fixture against a permissive schema. If this fails,
the inner loop is broken before any new code lands.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from apps.api.llm.fake_client import FakeLLMClient


class _PermissiveDict(BaseModel):
    model_config = {"extra": "allow"}


@pytest.mark.fast
def test_fake_backend_loads_smoke_fixture() -> None:
    client = FakeLLMClient(backend="fake")
    result = client.call(prompt="analyzer", fixture_id="m01", schema=_PermissiveDict)
    assert result is not None


@pytest.mark.fast
def test_fake_client_rejects_unknown_backend() -> None:
    with pytest.raises(ValueError):
        FakeLLMClient(backend="not-a-backend")
