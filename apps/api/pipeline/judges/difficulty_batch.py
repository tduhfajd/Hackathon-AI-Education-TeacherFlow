"""Batched DifficultyJudge — one Lite call for all variants (plan P3-A)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.judges.difficulty import _load_fixture as _load_single_fixture
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyBatchOutput,
    DifficultyBatchVerdict,
    DifficultyJudgeOutput,
    GeneratorOutput,
)
from apps.api.policies import PolicyRef, policy_summary_for_llm
from apps.api.policies.loader import PolicyDocument

PROMPT_NAME = "difficulty_judge_batch"
FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent.parent
    / "prompts"
    / "fixtures"
    / PROMPT_NAME
)


def _policy_ref(policy: PolicyDocument | PolicyRef) -> PolicyRef:
    if isinstance(policy, PolicyRef):
        return policy
    return PolicyRef(
        policy_name=policy.policy_name,
        policy_version=policy.policy_version,
    )


def difficulty_batch_judge(
    *,
    reference_text: str,
    reference_profile: AnalyzerOutput,
    variants: GeneratorOutput,
    fixture_id: str,
    request_id: str | None = None,
    policy: PolicyDocument | PolicyRef | None = None,
) -> list[DifficultyJudgeOutput]:
    """Return per-variant difficulty verdicts ordered by variant list."""
    variant_list = variants.variants
    n = len(variant_list)
    cassette_key = f"{fixture_id}_n{n}"
    backend = os.environ.get("LLM_BACKEND", "fake")
    policy_ref = _policy_ref(policy or PolicyRef(policy_name="base", policy_version="1.0"))

    if backend == "fake":
        batch = _fake_from_single_fixtures(fixture_id=fixture_id, n=n)
    elif backend == "recorded":
        client = RecordedLLMClient()
        batch = client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=DifficultyBatchOutput,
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
            schema=DifficultyBatchOutput,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "reference_profile_json": reference_profile.model_dump_json(indent=2),
                "policy_summary": policy_summary_for_llm(policy_ref),
                "variants_json": json.dumps(payload, ensure_ascii=False, indent=2),
            },
        )
    else:
        raise LLMError(f"unknown LLM_BACKEND: {backend!r}")

    by_idx = {v.idx: v for v in batch.verdicts}
    ordered: list[DifficultyJudgeOutput] = []
    for v in variant_list:
        entry = by_idx.get(v.idx)
        if entry is None:
            raise LLMError(
                f"difficulty batch missing idx={v.idx}; got {sorted(by_idx)}"
            )
        ordered.append(
            DifficultyJudgeOutput.model_validate(entry.model_dump(exclude={"idx"}))
        )
    return ordered


def _fake_from_single_fixtures(*, fixture_id: str, n: int) -> DifficultyBatchOutput:
    verdicts: list[DifficultyBatchVerdict] = []
    for i in range(n):
        one = _load_single_fixture(f"{fixture_id}_v{i}")
        verdicts.append(
            DifficultyBatchVerdict(idx=i, **one.model_dump(by_alias=True))
        )
    return DifficultyBatchOutput(verdicts=verdicts)
