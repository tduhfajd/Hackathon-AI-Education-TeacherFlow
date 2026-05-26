"""Deterministic pre-judges — skip LLM when rules already decide (plan P1-C)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    StructuralJudgeOutput,
)
from apps.api.pipeline.generation_params import normalize_locked_fragments
from apps.api.pipeline.worksheet_strip import (
    count_numbered_task_items,
    strip_worksheet_boilerplate,
)

_FRACTION_RE = re.compile(
    r"(\d+)\s*/\s*(\d+)",
    re.UNICODE,
)
_INT_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


@dataclass(frozen=True)
class GateVerdict:
    passed: bool
    detail: str = ""


@dataclass(frozen=True)
class CheapGateReport:
    answer_collisions: GateVerdict
    text_near_duplicates: GateVerdict
    invariant_hints: GateVerdict
    math_answer_class: GateVerdict
    numbered_item_count: GateVerdict
    locked_fragments: GateVerdict

    @property
    def all_passed(self) -> bool:
        return (
            self.answer_collisions.passed
            and self.text_near_duplicates.passed
            and self.invariant_hints.passed
            and self.math_answer_class.passed
            and self.numbered_item_count.passed
            and self.locked_fragments.passed
        )

    def needs_semantic_llm(self) -> bool:
        return not (
            self.answer_collisions.passed and self.text_near_duplicates.passed
        )

    def needs_structural_llm(self) -> bool:
        return not self.invariant_hints.passed or not self.locked_fragments.passed

    def needs_difficulty_llm(self, *, subject: str) -> bool:
        if subject == "english":
            return True
        return not self.math_answer_class.passed


def normalize_answer(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw.strip().lower())
    text = text.replace(",", ".")
    text = re.sub(r"\s+", "", text)
    return text


def _token_set(text: str) -> set[str]:
    lowered = unicodedata.normalize("NFKC", text.lower())
    tokens = re.findall(r"[а-яёa-z0-9]+", lowered, flags=re.UNICODE)
    return {t for t in tokens if len(t) > 1}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def check_answer_collisions(
    variants: GeneratorOutput,
    *,
    profile: AnalyzerOutput | None = None,
) -> GateVerdict:
    # Closed-choice grammar drills (articles, prepositions) often share one
    # correct token across variants — task.md lists answer-collision checks as optional.
    if profile is not None and profile.answer_form == "выбор":
        return GateVerdict(passed=True)

    if profile is not None and profile.answer_form in {"открытый", "текст"}:
        ops_blob = " ".join(o.lower() for o in profile.operations)
        if any(
            token in ops_blob
            for token in (
                "жанр",
                "категор",
                "тип",
                "вид",
                "классиф",
                "формулиров",
                "тема",
            )
        ):
            return GateVerdict(passed=True)

    seen: dict[str, list[int]] = {}
    for v in variants.variants:
        key = normalize_answer(v.answer)
        seen.setdefault(key, []).append(v.idx)
    dup_groups = [ids for ids in seen.values() if len(ids) > 1]
    if dup_groups:
        return GateVerdict(
            passed=False,
            detail=f"совпадающие ответы у вариантов: {dup_groups}",
        )
    return GateVerdict(passed=True)


def check_text_near_duplicates(
    variants: GeneratorOutput,
    *,
    threshold: float = 0.85,
) -> GateVerdict:
    pairs: list[tuple[int, int, float]] = []
    items = [(v.idx, _token_set(v.text)) for v in variants.variants]
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            idx_a, tok_a = items[i]
            idx_b, tok_b = items[j]
            sim = _jaccard(tok_a, tok_b)
            if sim >= threshold:
                pairs.append((idx_a, idx_b, sim))
    if pairs:
        return GateVerdict(
            passed=False,
            detail=f"похожие формулировки: {pairs}",
        )
    return GateVerdict(passed=True)


def check_invariant_hints(
    profile: AnalyzerOutput,
    variants: GeneratorOutput,
) -> GateVerdict:
    """Lightweight substring check for analyzer invariants (not a full structural judge)."""
    missing_by_idx: list[tuple[int, list[str]]] = []
    for v in variants.variants:
        text_lower = v.text.lower()
        missing: list[str] = []
        for inv in profile.invariants:
            probe = _invariant_probe(inv)
            if probe and probe not in text_lower:
                missing.append(inv)
        if missing:
            missing_by_idx.append((v.idx, missing))
    if missing_by_idx:
        return GateVerdict(
            passed=False,
            detail=f"не найдены инварианты: {missing_by_idx}",
        )
    return GateVerdict(passed=True)


def _invariant_probe(invariant: str) -> str:
    """Pick a short distinctive substring from an invariant phrase."""
    words = re.findall(r"[а-яёa-z0-9/]+", invariant.lower(), flags=re.UNICODE)
    words = [w for w in words if len(w) >= 4 and w not in {"задача", "формат", "ожидается"}]
    if not words:
        return ""
    return words[0]


def _answer_magnitude(answer: str) -> float | None:
    text = normalize_answer(answer)
    if "/" in text:
        parts = text.split("/")
        if len(parts) == 2:
            try:
                return float(parts[0]) / float(parts[1])
            except ValueError:
                return None
    m = _INT_RE.search(text)
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", "."))
    except ValueError:
        return None


def check_math_answer_class(
    profile: AnalyzerOutput,
    variants: GeneratorOutput,
) -> GateVerdict:
    if profile.subject != "math" or not profile.numeric_range_class:
        return GateVerdict(passed=True)

    for v in variants.variants:
        mag = _answer_magnitude(v.answer)
        if mag is None:
            continue
        if not _magnitude_in_class(mag, profile.numeric_range_class):
            return GateVerdict(
                passed=False,
                detail=(
                    f"вариант {v.idx}: ответ {v.answer!r} вне класса "
                    f"{profile.numeric_range_class}"
                ),
            )
    return GateVerdict(passed=True)


def _magnitude_in_class(value: float, numeric_range_class: str) -> bool:
    av = abs(value)
    match numeric_range_class:
        case "int_0_10":
            return av <= 10
        case "int_0_100":
            return av <= 100
        case "int_100_1000":
            return av <= 1000
        case "fractions":
            return True
        case "decimals":
            return True
        case "negative":
            return value < 0 or av <= 1000
        case "mixed":
            return True
        case _:
            return True


def _numbered_structure_applies(reference_text: str) -> bool:
    """Apply numbered-line parity only to multi-task worksheets (2+ tasks).

    Single questions with answer choices ``1) … 2) …`` on one or more lines are
    not worksheets — variants may lay out options on separate lines without
    violating structure.
    """
    return count_numbered_task_items(reference_text) >= 2


def check_numbered_item_count(
    reference_text: str,
    variants: GeneratorOutput,
) -> GateVerdict:
    """Fail when variant bodies have fewer/more numbered items than the reference."""
    if not _numbered_structure_applies(reference_text):
        return GateVerdict(passed=True)
    expected = count_numbered_task_items(reference_text)
    if expected == 0:
        return GateVerdict(passed=True)

    mismatches: list[tuple[int, int]] = []
    for v in variants.variants:
        actual = count_numbered_task_items(v.text)
        if actual != expected:
            mismatches.append((v.idx, actual))
    if mismatches:
        return GateVerdict(
            passed=False,
            detail=(
                f"ожидается {expected} пункта(ов) (1), 2), …); "
                f"фактически: {mismatches}"
            ),
        )
    return GateVerdict(passed=True)


def numbered_structure_verdict(
    *,
    expected: int,
    actual: int,
) -> StructuralJudgeOutput:
    """Deterministic structural fail when numbered item count diverges."""
    return StructuralJudgeOutput(
        pass_=False,
        missing_invariants=[f"число пронумерованных пунктов ({expected})"],
        extras=[],
        score=0,
        reasoning=(
            f"В эталоне {expected} пункта (1), 2), …), в варианте — {actual}. "
            "Сохрани нумерацию и не объединяй пункты в один абзац."
        ),
    )


def _locked_fragment_present(text: str, fragment: str) -> bool:
    if fragment in text:
        return True
    stripped = fragment.rstrip(".,;:!?")
    return bool(stripped and stripped in text)


def check_locked_fragments(
    variants: GeneratorOutput,
    fragments: list[str],
) -> GateVerdict:
    if not fragments:
        return GateVerdict(passed=True)
    missing: list[str] = []
    for variant in variants.variants:
        for frag in fragments:
            if not _locked_fragment_present(variant.text, frag):
                missing.append(f"#{variant.idx}: «{frag}»")
    if missing:
        return GateVerdict(
            passed=False,
            detail="; ".join(missing[:6]),
        )
    return GateVerdict(passed=True)


def locked_fragments_verdict(*, missing: list[str]) -> StructuralJudgeOutput:
    """Deterministic structural fail when a teacher-locked phrase was paraphrased."""
    return StructuralJudgeOutput(
        pass_=False,
        missing_invariants=[f"зафиксированный фрагмент: {m}" for m in missing],
        extras=[],
        score=0,
        reasoning=(
            "Учитель запретил менять указанные фрагменты условия — "
            "они должны встречаться в тексте варианта дословно, без синонимов."
        ),
    )


def apply_locked_fragments_structural_overlay(
    *,
    variants: GeneratorOutput,
    structural: list[StructuralJudgeOutput],
    locked_fragments: list[str] | None,
) -> list[StructuralJudgeOutput]:
    """Override structural verdicts when locked teacher fragments are missing."""
    fragments = normalize_locked_fragments(locked_fragments)
    if not fragments:
        return structural
    out: list[StructuralJudgeOutput] = []
    for variant, verdict in zip(variants.variants, structural, strict=True):
        missing = [f for f in fragments if not _locked_fragment_present(variant.text, f)]
        if missing:
            out.append(locked_fragments_verdict(missing=missing))
        else:
            out.append(verdict)
    return out


def apply_numbered_structural_overlay(
    *,
    reference_text: str,
    variants: GeneratorOutput,
    structural: list[StructuralJudgeOutput],
) -> list[StructuralJudgeOutput]:
    """Override structural verdicts when numbered item count does not match reference."""
    stripped_ref = strip_worksheet_boilerplate(reference_text)
    if not _numbered_structure_applies(stripped_ref):
        return structural
    expected = count_numbered_task_items(stripped_ref)
    if expected == 0:
        return structural

    out: list[StructuralJudgeOutput] = []
    for v, verdict in zip(variants.variants, structural, strict=True):
        actual = count_numbered_task_items(strip_worksheet_boilerplate(v.text))
        if actual != expected:
            out.append(
                numbered_structure_verdict(expected=expected, actual=actual)
            )
        else:
            out.append(verdict)
    return out


def run_cheap_gates(
    *,
    profile: AnalyzerOutput,
    variants: GeneratorOutput,
    reference_text: str | None = None,
    locked_fragments: list[str] | None = None,
) -> CheapGateReport:
    numbered = (
        check_numbered_item_count(reference_text, variants)
        if reference_text
        else GateVerdict(passed=True)
    )
    fragments = normalize_locked_fragments(locked_fragments)
    return CheapGateReport(
        answer_collisions=check_answer_collisions(variants, profile=profile),
        text_near_duplicates=check_text_near_duplicates(variants),
        invariant_hints=check_invariant_hints(profile, variants),
        math_answer_class=check_math_answer_class(profile, variants),
        numbered_item_count=numbered,
        locked_fragments=check_locked_fragments(variants, fragments),
    )
