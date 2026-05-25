"""Lite batch profile extraction when generator omits per-variant snapshots (plan P2-C)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    ProfileBatchLiteOutput,
    VariantProfileSnapshot,
)

PROMPT_NAME = "profile_batch_lite"
FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent / "prompts" / "fixtures" / PROMPT_NAME
)


def _reference_snapshot(reference: AnalyzerOutput) -> VariantProfileSnapshot:
    return VariantProfileSnapshot(
        steps=reference.steps,
        operations=reference.operations,
        bloom_level=reference.bloom_level,
        lexical_complexity=reference.lexical_complexity,
        answer_form=reference.answer_form,
        numeric_range_class=reference.numeric_range_class,
        solution_uniqueness=reference.solution_uniqueness,
        cefr_level=reference.cefr_level,
        grammar_targets=reference.grammar_targets,
        method_family=reference.method_family,
    )


def batch_variant_profiles_lite(
    *,
    reference: AnalyzerOutput,
    variants: list[GeneratedVariant],
    fixture_id: str,
    request_id: str | None = None,
) -> dict[int, AnalyzerOutput]:
    """One Lite call (or fixture) to fill missing variant profiles."""
    if not variants:
        return {}

    backend = os.environ.get("LLM_BACKEND", "fake")
    n = len(variants)
    cassette_key = f"{fixture_id}_n{n}"

    if backend == "fake":
        snap = _reference_snapshot(reference)
        return {
            v.idx: snap.to_analyzer_output(reference.subject) for v in variants
        }

    if backend == "recorded":
        client = RecordedLLMClient()
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=ProfileBatchLiteOutput,
            request_id=request_id,
        )
        return _map_batch_output(out, reference)

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get(
                "GIGACHAT_MODEL_LITE",
                os.environ.get("GIGACHAT_MODEL_LITE_DEFAULT", "GigaChat-2"),
            )
        )
        variants_payload = [
            {"idx": v.idx, "text": v.text, "answer": v.answer} for v in variants
        ]
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=ProfileBatchLiteOutput,
            request_id=request_id,
            variables={
                "reference_profile_json": json.dumps(
                    reference.model_dump(exclude={"invariants"}),
                    ensure_ascii=False,
                    indent=2,
                ),
                "variants_json": json.dumps(
                    variants_payload, ensure_ascii=False, indent=2
                ),
            },
        )
        return _map_batch_output(out, reference)

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def _map_batch_output(
    out: ProfileBatchLiteOutput,
    reference: AnalyzerOutput,
) -> dict[int, AnalyzerOutput]:
    profiles: dict[int, AnalyzerOutput] = {}
    for entry in out.profiles:
        profiles[entry.idx] = entry.profile.to_analyzer_output(reference.subject)
    return profiles
