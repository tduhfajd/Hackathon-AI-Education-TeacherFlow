"""DifficultyJudge — compares a variant's cognitive load to the reference.

Day 3 PR #14. Takes the original task text, one variant's text, and the
analyzer profile of the original. Asks the LLM to estimate delta on a
-3..+3 scale and pass iff abs(delta) ≤ 1. Plan §4.2 — second of three
judge votes feeding the majority rule in voting.py (PR #15).

Cassette key is `{fixture_id}_v{variant_idx}`, mirroring structural_judge.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.closerouter_client import CloseRouterClient
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.schemas import AnalyzerOutput, DifficultyJudgeOutput

PROMPT_NAME = "difficulty_judge"
FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent.parent
    / "prompts"
    / "fixtures"
    / PROMPT_NAME
)


def difficulty_judge(
    *,
    reference_text: str,
    variant_text: str,
    reference_profile: AnalyzerOutput,
    fixture_id: str,
    variant_idx: int,
    request_id: str | None = None,
) -> DifficultyJudgeOutput:
    """Judge whether `variant_text` matches `reference_text` in cognitive load.

    Fake/recorded backends ignore reference_text/variant_text and replay
    from disk — `fixture_id` + `variant_idx` form the cassette key.
    """
    backend = os.environ.get("LLM_BACKEND", "fake")
    cassette_key = f"{fixture_id}_v{variant_idx}"

    if backend == "fake":
        return _load_fixture(cassette_key)

    if backend == "recorded":
        client = RecordedLLMClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=DifficultyJudgeOutput,
            request_id=request_id,
        )

    if backend == "closerouter":
        client = CloseRouterClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=DifficultyJudgeOutput,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "variant_text": variant_text,
                "reference_profile_json": reference_profile.model_dump_json(indent=2),
            },
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_JUDGE", os.environ.get("GIGACHAT_MODEL_LITE", "GigaChat-2"))
        )
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=DifficultyJudgeOutput,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "variant_text": variant_text,
                "reference_profile_json": reference_profile.model_dump_json(indent=2),
            },
        )

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def _load_fixture(cassette_key: str) -> DifficultyJudgeOutput:
    path = FIXTURES_DIR / f"{cassette_key}.json"
    if not path.exists():
        raise LLMError(
            f"DifficultyJudge fixture missing: {path}. Available fixtures: "
            f"{sorted(p.stem for p in FIXTURES_DIR.glob('*.json'))}"
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_meta", None)
    return DifficultyJudgeOutput.model_validate(raw)
