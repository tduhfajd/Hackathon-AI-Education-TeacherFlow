"""Deterministic math variation for fraction-of-number tasks (plan P4-A).

When the reference matches a known template and only the «numbers» strategy is
selected, we sample new numerals in the same numeric_range_class and recompute
answers — zero LLM calls for the N-variant body.
"""

from __future__ import annotations

import random
import re
from fractions import Fraction

from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    VariantProfileSnapshot,
)
from apps.api.pipeline.variation_types import normalize_variation_types

_FRACTION_OF_RE = re.compile(
    r"(?:найдите|найти|вычислите|сколько\s+составляет)?\s*"
    r"(\d+)\s*/\s*(\d+)\s+от\s+(?:числа\s+)?(\d+)",
    re.IGNORECASE | re.UNICODE,
)


def _numbers_only(variation_types: list[str] | None) -> bool:
    normalized = normalize_variation_types(variation_types)
    return normalized == ["numbers"]


def _sample_base(
    *,
    rng: random.Random,
    numeric_range_class: str | None,
    exclude: set[int],
) -> int:
    """Pick a new whole-number base distinct from ``exclude``."""
    for _ in range(40):
        if numeric_range_class == "int_0_10":
            base = rng.randint(4, 99)
        elif numeric_range_class == "int_0_100":
            base = rng.randint(10, 200)
        elif numeric_range_class == "int_100_1000":
            base = rng.randint(100, 999)
        else:
            base = rng.randint(12, 180)
        if base not in exclude:
            return base
    return max(exclude) + 7 if exclude else 48


def try_template_generate(
    *,
    task_text: str,
    profile: AnalyzerOutput,
    n_variants: int,
    variation_types: list[str] | None,
) -> GeneratorOutput | None:
    """Return N variants without LLM when a fraction-of-number template matches."""
    if not _numbers_only(variation_types):
        return None
    if profile.subject != "math":
        return None
    if profile.solution_uniqueness not in (None, "unique"):
        return None

    match = _FRACTION_OF_RE.search(task_text)
    if not match:
        return None

    num = int(match.group(1))
    den = int(match.group(2))
    if den == 0:
        return None

    rng = random.Random(hash(task_text) & 0xFFFFFFFF)
    used_bases: set[int] = {int(match.group(3))}
    variants: list[GeneratedVariant] = []
    snap = VariantProfileSnapshot(
        steps=profile.steps,
        operations=list(profile.operations),
        bloom_level=profile.bloom_level,
        lexical_complexity=profile.lexical_complexity,
        answer_form=profile.answer_form,
        numeric_range_class=profile.numeric_range_class,
        solution_uniqueness=profile.solution_uniqueness,
        method_family=profile.method_family,
    )

    for idx in range(n_variants):
        base = _sample_base(
            rng=rng,
            numeric_range_class=profile.numeric_range_class,
            exclude=used_bases,
        )
        used_bases.add(base)
        answer_frac = Fraction(num, den) * base
        if answer_frac.denominator == 1:
            answer_str = str(answer_frac.numerator)
        else:
            answer_str = f"{answer_frac.numerator}/{answer_frac.denominator}"

        text = (
            f"Найдите {num}/{den} от числа {base}. "
            f"Запишите ответ в виде числа или дроби."
        )
        variants.append(
            GeneratedVariant(
                idx=idx,
                text=text,
                answer=answer_str,
                profile=snap,
            )
        )

    return GeneratorOutput(variants=variants)
