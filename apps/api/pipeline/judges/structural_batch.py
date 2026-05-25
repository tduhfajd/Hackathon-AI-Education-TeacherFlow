"""Batched StructuralJudge — one Lite call for all variants (plan P3-A)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.judges.structural import _load_fixture as _load_single_fixture
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratorOutput,
    StructuralBatchOutput,
    StructuralBatchVerdict,
    StructuralJudgeOutput,
)

PROMPT_NAME = "structural_judge_batch"
FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent.parent
    / "prompts"
    / "fixtures"
    / PROMPT_NAME
)


def structural_batch_judge(
    *,
    analyzer_output: AnalyzerOutput,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None = None,
) -> list[StructuralJudgeOutput]:
    """Return per-variant structural verdicts ordered by contiguous idx 0..N-1."""
    variant_list = variants.variants
    n = len(variant_list)
    cassette_key = f"{fixture_id}_n{n}"
    backend = os.environ.get("LLM_BACKEND", "fake")

    if backend == "fake":
        batch = _fake_from_single_fixtures(fixture_id=fixture_id, n=n)
    elif backend == "recorded":
        client = RecordedLLMClient()
        batch = client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=StructuralBatchOutput,
            request_id=request_id,
        )
    elif backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get(
                "GIGACHAT_MODEL_JUDGE",
                os.environ.get("GIGACHAT_MODEL_LITE", "GigaChat-2"),
            )
        )
        payload = [{"idx": v.idx, "text": v.text, "answer": v.answer} for v in variant_list]
        batch = client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=StructuralBatchOutput,
            request_id=request_id,
            variables={
                "invariants_json": json.dumps(
                    analyzer_output.invariants, ensure_ascii=False, indent=2
                ),
                "variants_json": json.dumps(payload, ensure_ascii=False, indent=2),
            },
        )
    else:
        raise LLMError(f"unknown LLM_BACKEND: {backend!r}")

    by_idx = {v.idx: v for v in batch.verdicts}
    ordered: list[StructuralJudgeOutput] = []
    for v in variant_list:
        entry = by_idx.get(v.idx)
        if entry is None:
            ordered.append(
                StructuralJudgeOutput(
                    pass_=False,
                    missing_invariants=["неполный ответ batch structural judge"],
                    extras=[],
                    score=0,
                    reasoning=(
                        f"structural batch truncated: expected idx={v.idx}, "
                        f"got {sorted(by_idx)}"
                    ),
                )
            )
            continue
        ordered.append(
            StructuralJudgeOutput.model_validate(entry.model_dump(exclude={"idx"}))
        )
    return ordered


def _fake_from_single_fixtures(*, fixture_id: str, n: int) -> StructuralBatchOutput:
    """Synthesize batch output from per-variant fake fixtures (no duplicate files)."""
    verdicts: list[StructuralBatchVerdict] = []
    for i in range(n):
        one = _load_single_fixture(f"{fixture_id}_v{i}")
        verdicts.append(
            StructuralBatchVerdict(idx=i, **one.model_dump(by_alias=True))
        )
    return StructuralBatchOutput(verdicts=verdicts)
