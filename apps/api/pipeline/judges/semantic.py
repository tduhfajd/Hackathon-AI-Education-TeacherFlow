"""SemanticJudge — set-level uniqueness across all N variants.

Day 3 PR #15. Unlike Structural and Difficulty (per-variant judges),
SemanticJudge takes the entire GeneratorOutput at once and looks for:
  - paraphrase pairs (formulations matching >70%)
  - answer collisions (same answer across variants)
  - trivial copies (single-token substitutions)

Plan §4.3 — third of three judge votes feeding the voting layer.
Cassette key is `{fixture_id}_n{N}` because the output depends on the
whole set, not on any single variant.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.closerouter_client import CloseRouterClient
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.schemas import GeneratorOutput, SemanticJudgeOutput

PROMPT_NAME = "semantic_judge"
FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent.parent
    / "prompts"
    / "fixtures"
    / PROMPT_NAME
)


def semantic_judge(
    *,
    reference_text: str,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None = None,
) -> SemanticJudgeOutput:
    """Judge whether the variant set is internally unique and diverse.

    Fake/recorded backends ignore the variants and replay from disk —
    `fixture_id` + N form the cassette key.
    """
    backend = os.environ.get("LLM_BACKEND", "fake")
    cassette_key = f"{fixture_id}_n{len(variants.variants)}"

    if backend == "fake":
        return _load_fixture(cassette_key)

    if backend == "recorded":
        client = RecordedLLMClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=SemanticJudgeOutput,
            request_id=request_id,
        )

    if backend == "closerouter":
        client = CloseRouterClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=SemanticJudgeOutput,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "variants_json": variants.model_dump_json(indent=2),
            },
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_JUDGE", os.environ.get("GIGACHAT_MODEL_LITE", "GigaChat-2"))
        )
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=SemanticJudgeOutput,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "variants_json": variants.model_dump_json(indent=2),
            },
        )

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def _load_fixture(cassette_key: str) -> SemanticJudgeOutput:
    path = FIXTURES_DIR / f"{cassette_key}.json"
    if not path.exists():
        raise LLMError(
            f"SemanticJudge fixture missing: {path}. Available fixtures: "
            f"{sorted(p.stem for p in FIXTURES_DIR.glob('*.json'))}"
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_meta", None)
    return SemanticJudgeOutput.model_validate(raw)
