"""StructuralJudge — checks invariant preservation per variant.

Day 3 PR #13. Takes the analyzer's invariants[] (extracted once from the
reference task) and one variant's text, and asks the LLM: are all
invariants still satisfied? Plan §4.1 — one of three judge votes feeding
the majority rule in voting.py (PR #15).

The cassette key is `{fixture_id}_v{variant_idx}` because each variant
gets its own judge call.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.closerouter_client import CloseRouterClient
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.schemas import AnalyzerOutput, StructuralJudgeOutput

PROMPT_NAME = "structural_judge"
FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent.parent
    / "prompts"
    / "fixtures"
    / PROMPT_NAME
)


def structural_judge(
    *,
    analyzer_output: AnalyzerOutput,
    variant_text: str,
    fixture_id: str,
    variant_idx: int,
    request_id: str | None = None,
) -> StructuralJudgeOutput:
    """Judge whether `variant_text` preserves the invariants from `analyzer_output`.

    Fake/recorded backends ignore variant_text and replay from disk —
    `fixture_id` + `variant_idx` form the cassette key.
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
            schema=StructuralJudgeOutput,
            request_id=request_id,
        )

    if backend == "closerouter":
        client = CloseRouterClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=StructuralJudgeOutput,
            request_id=request_id,
            variables={
                "invariants_json": json.dumps(
                    analyzer_output.invariants, ensure_ascii=False, indent=2
                ),
                "variant_text": variant_text,
            },
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_JUDGE", os.environ.get("GIGACHAT_MODEL_LITE", "GigaChat-2"))
        )
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=StructuralJudgeOutput,
            request_id=request_id,
            variables={
                "invariants_json": json.dumps(
                    analyzer_output.invariants, ensure_ascii=False, indent=2
                ),
                "variant_text": variant_text,
            },
        )

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def _load_fixture(cassette_key: str) -> StructuralJudgeOutput:
    path = FIXTURES_DIR / f"{cassette_key}.json"
    if not path.exists():
        raise LLMError(
            f"StructuralJudge fixture missing: {path}. Available fixtures: "
            f"{sorted(p.stem for p in FIXTURES_DIR.glob('*.json'))}"
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_meta", None)
    return StructuralJudgeOutput.model_validate(raw)
