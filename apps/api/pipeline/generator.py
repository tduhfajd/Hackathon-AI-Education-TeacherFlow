"""Generator — produces N variants of one reference task.

Day 3 deliverable. Input: original task text + analyzer profile + N.
Output: GeneratorOutput (list of N variants). Validation here is
structural; the judges (Day 3 PR #13-#15) decide semantic quality.

Schema validation rejects:
  - duplicate or non-contiguous idx values
  - N outside 2..10 (plan §1.2 cap)
  - empty text/answer

Backend selection mirrors analyzer.py: fake (canned fixture for unit
tests), recorded (cassette replay for CI), gigachat (production + dev with live key).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.config import get_settings
from apps.api.llm.base import LLMError
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.generation_params import (
    format_locked_fragments_for_prompt,
    format_number_range_for_prompt,
    normalize_locked_fragments,
    normalize_number_range,
)
from apps.api.pipeline.variation_types import (
    format_variation_types_for_prompt,
    normalize_variation_types,
)
from apps.api.exports.math_delimiters import (
    normalize_answer_math,
    normalize_caret_math_delimiters,
)
from apps.api.pipeline.worksheet_strip import strip_worksheet_boilerplate
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    SingleGeneratorOutput,
    VotingDecision,
)
from apps.api.subjects.generator_guidance import format_subject_family_rules
from apps.api.subjects.pack import build_subject_pack_json

_NO_REPAIR_NOTES = "Нет — это первичная генерация, обратная связь от судей не требуется."

PROMPT_NAME = "generator"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "prompts" / "fixtures" / PROMPT_NAME

# Multi-item worksheets (3–4+ пунктов) × N variants (до 10) need a large completion budget.
_GENERATOR_MAX_TOKENS_CAP = 16384
# Per-variant estimate: text + answer + profile JSON with LaTeX (~1.0–1.4k tokens each).
_GENERATOR_TOKENS_PER_VARIANT = 1300
_GENERATOR_TOKENS_BASE = 1200


def _generator_max_tokens(n_variants: int) -> int:
    """Completion budget scaled by N, capped by env/code limits (not a flat floor)."""
    settings = get_settings()
    scaled = _GENERATOR_TOKENS_PER_VARIANT * n_variants + _GENERATOR_TOKENS_BASE
    cap = min(_GENERATOR_MAX_TOKENS_CAP, settings.gigachat_max_tokens_generator)
    return min(cap, max(4096, scaled))


def _strip_variant_bodies(output: GeneratorOutput) -> GeneratorOutput:
    return output.model_copy(
        update={
            "variants": [
                v.model_copy(
                    update={
                        "text": normalize_caret_math_delimiters(
                            strip_worksheet_boilerplate(v.text)
                        ),
                        "answer": normalize_answer_math(v.answer)
                        if v.answer
                        else v.answer,
                    }
                )
                for v in output.variants
            ]
        }
    )


def format_repair_notes(
    decisions: list[VotingDecision],
    variants: GeneratorOutput,
) -> str:
    """Build judge/profile feedback for a repair regeneration pass.

    Only variants with ``decision == "repair"`` are included so the generator
    knows which idx values failed and why.
    """
    repair_decisions = [d for d in decisions if d.decision == "repair"]
    if not repair_decisions:
        return _NO_REPAIR_NOTES

    by_idx = {v.idx: v for v in variants.variants}
    lines = [
        "Предыдущий набор вариантов не прошёл проверку. Сгенерируй новый полный "
        "набор из N вариантов, исправив проблемы ниже. Сохрани профиль сложности "
        "и инварианты оригинала.",
        "",
    ]
    for decision in sorted(repair_decisions, key=lambda d: d.variant_idx):
        lines.append(f"### Вариант {decision.variant_idx}")
        variant = by_idx.get(decision.variant_idx)
        if variant is not None:
            lines.append(f"Текст: {variant.text}")
            lines.append(f"Ответ: {variant.answer}")
        if decision.reasons:
            for reason in decision.reasons:
                lines.append(f"- {reason}")
        else:
            lines.append("- (причина не указана судьями)")
        lines.append("")
    return "\n".join(lines).strip()


def _generator_variables(
    *,
    task_text: str,
    expected_answer: str,
    profile: AnalyzerOutput,
    n_variants: int,
    repair_notes: str | None,
    variation_types: list[str] | None,
    locked_fragments: list[str] | None = None,
    number_range: dict | None = None,
) -> dict[str, str]:
    types = normalize_variation_types(variation_types)
    fragments = normalize_locked_fragments(locked_fragments)
    nr = normalize_number_range(number_range)
    return {
        "task_text": strip_worksheet_boilerplate(task_text),
        "expected_answer": expected_answer,
        "profile_json": profile.model_dump_json(indent=2),
        "subject_pack_json": build_subject_pack_json(
            task_subject=profile.subject,
            grade_level=profile.grade_level,
            course_slug=profile.course_slug,
        ),
        "subject_family_rules": format_subject_family_rules(
            subject=profile.subject,
            method_family=profile.method_family,
        ),
        "n_variants": str(n_variants),
        "repair_notes": repair_notes if repair_notes is not None else _NO_REPAIR_NOTES,
        "variation_types": format_variation_types_for_prompt(
            types, locked_fragments=fragments
        ),
        "locked_fragments": format_locked_fragments_for_prompt(fragments),
        "number_range": format_number_range_for_prompt(nr),
    }


def generate(
    *,
    task_text: str,
    expected_answer: str,
    profile: AnalyzerOutput,
    n_variants: int,
    fixture_id: str,
    request_id: str | None = None,
    repair_notes: str | None = None,
    variation_types: list[str] | None = None,
    locked_fragments: list[str] | None = None,
    number_range: dict | None = None,
) -> GeneratorOutput:
    """Generate `n_variants` variants of `task_text` preserving `profile`.

    Live backends substitute task_text, expected_answer, profile_json,
    n_variants, and repair_notes into the prompt template. Fake/recorded
    backends ignore those args and replay from disk.

    On orchestrator repair retries, pass ``format_repair_notes(decisions, variants)``
    so the LLM sees per-variant judge and profile-distance feedback.

    ``variation_types`` selects which variation strategies the teacher enabled
    (numbers / context / synonyms); defaults to all three.

    `fixture_id` is the goldset key (e.g. "m01"). Convention for cassettes:
    `generator__{fixture_id}_n{n_variants}.json` — N is part of the
    cassette key because output length is parameter-dependent.
    """
    if not 2 <= n_variants <= 10:
        # Schema validation catches this on output too, but we'd rather
        # not pay an LLM call to find out we asked for 1 variant.
        raise ValueError(f"n_variants must be in [2, 10]; got {n_variants}")

    backend = os.environ.get("LLM_BACKEND", "fake")
    cassette_key = f"{fixture_id}_n{n_variants}"

    if backend == "fake":
        return _strip_variant_bodies(_load_fixture(cassette_key))

    if backend == "recorded":
        client = RecordedLLMClient()
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=GeneratorOutput,
            request_id=request_id,
        )
        return _strip_variant_bodies(out)

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_GENERATOR", os.environ.get("GIGACHAT_MODEL_PRO", "GigaChat-2-Pro"))
        )
        variables = _generator_variables(
            task_text=task_text,
            expected_answer=expected_answer,
            profile=profile,
            n_variants=n_variants,
            repair_notes=repair_notes,
            variation_types=variation_types,
            locked_fragments=locked_fragments,
            number_range=number_range,
        )
        token_budget = _generator_max_tokens(n_variants)
        try:
            out = client.call(
                prompt=PROMPT_NAME,
                fixture_id=cassette_key,
                schema=GeneratorOutput,
                request_id=request_id,
                variables=variables,
                max_tokens=token_budget,
            )
        except LLMError as exc:
            if "not valid JSON" not in str(exc) or token_budget >= _GENERATOR_MAX_TOKENS_CAP:
                raise
            out = client.call(
                prompt=PROMPT_NAME,
                fixture_id=cassette_key,
                schema=GeneratorOutput,
                request_id=request_id,
                variables=variables,
                max_tokens=_GENERATOR_MAX_TOKENS_CAP,
            )
        return _strip_variant_bodies(out)

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def _load_fixture(cassette_key: str) -> GeneratorOutput:
    path = FIXTURES_DIR / f"{cassette_key}.json"
    if not path.exists():
        raise LLMError(
            f"Generator fixture missing: {path}. Available fixtures: "
            f"{sorted(p.stem for p in FIXTURES_DIR.glob('*.json'))}"
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_meta", None)
    return GeneratorOutput.model_validate(raw)


def generate_single(
    *,
    task_text: str,
    expected_answer: str,
    profile: AnalyzerOutput,
    variant_idx: int,
    fixture_id: str,
    request_id: str | None = None,
    repair_notes: str | None = None,
    variation_types: list[str] | None = None,
    locked_fragments: list[str] | None = None,
    number_range: dict | None = None,
) -> GeneratedVariant:
    """Generate exactly one replacement variant at `variant_idx`.

    Used by regenerate-single (Day 6). Calls the same LLM prompt with
    n_variants=1, parses as SingleGeneratorOutput, and returns the single
    GeneratedVariant with its idx overwritten to `variant_idx`.
    """
    backend = os.environ.get("LLM_BACKEND", "fake")

    if backend == "fake":
        # Extract one variant from an existing multi-variant fixture.
        multi = _load_fixture(f"{fixture_id}_n3")
        src = multi.variants[variant_idx % len(multi.variants)]
        return GeneratedVariant(
            idx=variant_idx,
            text=normalize_caret_math_delimiters(
                strip_worksheet_boilerplate(src.text)
            ),
            answer=normalize_answer_math(src.answer) if src.answer else src.answer,
            profile=src.profile,
        )

    if backend == "recorded":
        client = RecordedLLMClient()
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=f"{fixture_id}_n1_v{variant_idx}",
            schema=SingleGeneratorOutput,
            request_id=request_id,
        )
        v = out.variants[0]
        return GeneratedVariant(
            idx=variant_idx,
            text=normalize_caret_math_delimiters(
                strip_worksheet_boilerplate(v.text)
            ),
            answer=normalize_answer_math(v.answer) if v.answer else v.answer,
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_GENERATOR", os.environ.get("GIGACHAT_MODEL_PRO", "GigaChat-2-Pro"))
        )
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=f"{fixture_id}_n1_v{variant_idx}",
            schema=SingleGeneratorOutput,
            request_id=request_id,
            variables=_generator_variables(
                task_text=task_text,
                expected_answer=expected_answer,
                profile=profile,
                n_variants=1,
                repair_notes=repair_notes,
                variation_types=variation_types,
                locked_fragments=locked_fragments,
                number_range=number_range,
            ),
            max_tokens=_generator_max_tokens(1),
        )
        v = out.variants[0]
        return GeneratedVariant(
            idx=variant_idx,
            text=normalize_caret_math_delimiters(
                strip_worksheet_boilerplate(v.text)
            ),
            answer=normalize_answer_math(v.answer) if v.answer else v.answer,
        )

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")
