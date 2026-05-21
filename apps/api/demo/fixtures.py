"""Load canned EvaluationView payloads for DEMO_MODE."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    DifficultyJudgeOutput,
    GeneratedVariant,
    GeneratorOutput,
    SemanticJudgeOutput,
    StructuralJudgeOutput,
    VotingDecision,
)

_DEMO_DIR = Path(__file__).parent


@dataclass(frozen=True)
class DemoPayload:
    profile: AnalyzerOutput
    variants: GeneratorOutput
    structural_results: list[StructuralJudgeOutput]
    difficulty_results: list[DifficultyJudgeOutput]
    semantic_result: SemanticJudgeOutput
    decisions: list[VotingDecision]


def load_demo_fixture(fixture_id: str) -> DemoPayload:
    """Load a canned demo payload by fixture id (e.g. m01, e01)."""
    path = _DEMO_DIR / f"{fixture_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"demo fixture not found: {fixture_id}")

    raw = json.loads(path.read_text(encoding="utf-8"))
    profile = AnalyzerOutput.model_validate(raw["analyzed_json"])

    variants_raw = raw["variants"]
    variants = GeneratorOutput(
        variants=[
            GeneratedVariant(
                idx=v["idx"],
                text=v["content"],
                answer=v.get("answer") or "",
            )
            for v in variants_raw
        ]
    )

    semantic = SemanticJudgeOutput.model_validate(raw["semantic"])
    structural_results: list[StructuralJudgeOutput] = []
    difficulty_results: list[DifficultyJudgeOutput] = []
    decisions: list[VotingDecision] = []

    for v in variants_raw:
        jr = v["judge_results_json"]
        structural_results.append(
            StructuralJudgeOutput.model_validate(jr["structural"])
        )
        difficulty_results.append(
            DifficultyJudgeOutput.model_validate(jr["difficulty"])
        )
        decisions.append(
            VotingDecision(
                variant_idx=v["idx"],
                decision=jr["decision"],
                pass_count=jr["pass_count"],
                reasons=jr.get("reasons", []),
            )
        )

    return DemoPayload(
        profile=profile,
        variants=variants,
        structural_results=structural_results,
        difficulty_results=difficulty_results,
        semantic_result=semantic,
        decisions=decisions,
    )
