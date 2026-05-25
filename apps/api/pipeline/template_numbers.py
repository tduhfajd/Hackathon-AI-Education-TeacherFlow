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

_LINEAR_EQUATION_RE = re.compile(
    r"решите\s+уравнение:\s*(\d+)\s*x\s*\+\s*(\d+)\s*=\s*(\d+)",
    re.IGNORECASE | re.UNICODE,
)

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


def _try_linear_equation_template(
    *,
    task_text: str,
    profile: AnalyzerOutput,
    n_variants: int,
) -> GeneratorOutput | None:
    """Two-step linear equations ax+b=c with integer solution — no LaTeX/LLM."""
    match = _LINEAR_EQUATION_RE.search(task_text)
    if not match:
        return None
    if profile.steps not in (1, 2, 3):
        return None

    rng = random.Random(hash(task_text) & 0xFFFFFFFF)
    used_roots: set[tuple[int, int, int]] = set()
    used_answers: set[str] = set()
    orig = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    used_roots.add(orig)
    used_answers.add(str((orig[2] - orig[1]) // orig[0]))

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
    variants: list[GeneratedVariant] = []

    for idx in range(n_variants):
        for _ in range(50):
            a = rng.randint(2, 9)
            x = rng.randint(2, 20)
            b = rng.randint(1, 25)
            c = a * x + b
            key = (a, b, c)
            answer = str(x)
            if key not in used_roots and c > b and answer not in used_answers:
                used_roots.add(key)
                used_answers.add(answer)
                variants.append(
                    GeneratedVariant(
                        idx=idx,
                        text=f"Решите уравнение: {a}x + {b} = {c}.",
                        answer=answer,
                        profile=snap,
                    )
                )
                break
        else:
            return None

    return GeneratorOutput(variants=variants)


def try_template_generate(
    *,
    task_text: str,
    profile: AnalyzerOutput,
    n_variants: int,
    variation_types: list[str] | None,
) -> GeneratorOutput | None:
    """Return N variants without LLM when a known math template matches."""
    if not _numbers_only(variation_types):
        return None
    if profile.subject != "math":
        return None
    if profile.solution_uniqueness not in (None, "unique"):
        return None

    linear = _try_linear_equation_template(
        task_text=task_text,
        profile=profile,
        n_variants=n_variants,
    )
    if linear is not None:
        return linear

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
