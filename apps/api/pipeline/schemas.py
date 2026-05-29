"""Pipeline schemas — Pydantic v2 models that LLM responses validate against.

Day 2 lands the AnalyzerOutput. GeneratorOutput, judge schemas, etc.
follow on Days 3–6.

Source of truth: `docs/difficulty-methodology.md` §2.
The analyzer extracts a difficulty profile of 5 base axes + subject-specific
extensions (math: numeric_range_class, solution_uniqueness; english: cefr_level,
grammar_targets).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

# Legacy demo subjects + unknown; catalog slugs are open-ended strings.
LEGACY_ANALYZER_SUBJECTS = frozenset({"math", "english", "unknown"})
SUBJECTS = ("math", "english", "unknown")  # kept for docs / older references
BLOOM_LEVELS = ("remember", "understand", "apply", "analyze", "evaluate", "create")
LEXICAL_LEVELS = ("A1", "A2", "B1", "B2", "C1")
ANSWER_FORMS = ("число", "выражение", "список", "текст", "выбор")
NUMERIC_RANGES = (
    "int_0_10",
    "int_0_100",
    "int_100_1000",
    "fractions",
    "decimals",
    "negative",
    "mixed",
)
SOLUTION_UNIQUENESS = ("unique", "multiple", "parametric")


class AnalyzerOutput(BaseModel):
    """Difficulty profile extracted by the analyzer LLM.

    The 7 base fields are required for every subject. The subject-specific
    fields (numeric_range_class, solution_uniqueness for math; cefr_level,
    grammar_targets for english) are required for their subject and must be
    null for the other — the cross-axis validator below enforces this so
    we don't end up with stale english fields hanging off a math task.
    """

    subject: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Catalog slug (e.g. history) or legacy math/english/unknown.",
    )
    method_family: str | None = Field(
        default=None,
        max_length=50,
        description="Method family from subject catalog when task metadata is set.",
    )
    grade_level: int | None = Field(default=None, ge=1, le=11)
    course_slug: str | None = Field(default=None, max_length=50)
    subject_traits: dict[str, Any] | None = Field(
        default=None,
        description="Optional subject-specific traits from the analyzer (non-demo subjects).",
    )
    steps: int = Field(..., ge=1, le=20, description="Atomic solution steps.")
    operations: list[str] = Field(..., min_length=1, max_length=10)
    bloom_level: Literal["remember", "understand", "apply", "analyze", "evaluate", "create"]
    lexical_complexity: Literal["A1", "A2", "B1", "B2", "C1"]
    answer_form: Literal["число", "выражение", "список", "текст", "выбор"]
    invariants: list[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description=(
            "Plain-language invariants that must hold in every generated variant. "
            "StructuralJudge checks these against each variant text. Example for "
            "'Найдите 3/4 от числа 60': ['задача на нахождение дроби от числа', "
            "'формат: найти X/Y от Z', 'единственный численный ответ']."
        ),
    )

    # Math-specific — required if subject == 'math', null otherwise.
    numeric_range_class: (
        Literal["int_0_10", "int_0_100", "int_100_1000", "fractions", "decimals", "negative", "mixed"]
        | None
    ) = None
    solution_uniqueness: Literal["unique", "multiple", "parametric"] | None = None

    # English-specific — required if subject == 'english', null otherwise.
    cefr_level: Literal["A1", "A2", "B1", "B2", "C1"] | None = None
    grammar_targets: list[str] | None = None

    @model_validator(mode="before")
    @classmethod
    def _coerce_subject_extensions(cls, data: object) -> object:
        """Drop cross-subject fields the LLM sometimes copies by mistake."""
        if not isinstance(data, dict):
            return data
        subject = data.get("subject")
        out = dict(data)
        if subject == "math":
            out["cefr_level"] = None
            out["grammar_targets"] = None
        elif subject == "english":
            out["numeric_range_class"] = None
            out["solution_uniqueness"] = None
        elif subject == "unknown":
            out["numeric_range_class"] = None
            out["solution_uniqueness"] = None
            out["cefr_level"] = None
            out["grammar_targets"] = None
        else:
            out["numeric_range_class"] = None
            out["solution_uniqueness"] = None
            out["cefr_level"] = None
            out["grammar_targets"] = None
        return out

    @model_validator(mode="after")
    def _check_subject_extensions(self) -> "AnalyzerOutput":
        if self.subject == "math":
            if self.numeric_range_class is None or self.solution_uniqueness is None:
                raise ValueError(
                    "subject=math requires numeric_range_class and solution_uniqueness"
                )
        elif self.subject == "english":
            if self.cefr_level is None or not self.grammar_targets:
                raise ValueError(
                    "subject=english requires cefr_level and grammar_targets"
                )
        elif self.subject not in LEGACY_ANALYZER_SUBJECTS:
            if self.numeric_range_class is not None or self.solution_uniqueness is not None:
                raise ValueError(
                    f"subject={self.subject!r} must not set math extension fields"
                )
            if self.cefr_level is not None or self.grammar_targets:
                raise ValueError(
                    f"subject={self.subject!r} must not set english extension fields"
                )
        return self


class VariantProfileSnapshot(BaseModel):
    """Per-variant difficulty axes returned by the generator (plan P2).

    Subset of AnalyzerOutput — used for deterministic profile-distance without
    N separate analyzer LLM calls.
    """

    steps: int = Field(..., ge=1, le=20)
    operations: list[str] = Field(..., min_length=1, max_length=10)
    bloom_level: Literal["remember", "understand", "apply", "analyze", "evaluate", "create"]
    lexical_complexity: Literal["A1", "A2", "B1", "B2", "C1"]
    answer_form: Literal["число", "выражение", "список", "текст", "выбор"]
    numeric_range_class: (
        Literal["int_0_10", "int_0_100", "int_100_1000", "fractions", "decimals", "negative", "mixed"]
        | None
    ) = None
    solution_uniqueness: Literal["unique", "multiple", "parametric"] | None = None
    cefr_level: Literal["A1", "A2", "B1", "B2", "C1"] | None = None
    grammar_targets: list[str] | None = None
    method_family: str | None = Field(
        default=None,
        max_length=50,
        description="Method family echoed from reference profile for profile-distance.",
    )

    def to_analyzer_output(self, subject: str) -> "AnalyzerOutput":
        return AnalyzerOutput(
            subject=subject,
            steps=self.steps,
            operations=self.operations,
            bloom_level=self.bloom_level,
            lexical_complexity=self.lexical_complexity,
            answer_form=self.answer_form,
            invariants=["(from generator profile snapshot)"],
            numeric_range_class=self.numeric_range_class,
            solution_uniqueness=self.solution_uniqueness,
            cefr_level=self.cefr_level,
            grammar_targets=self.grammar_targets,
            method_family=self.method_family,
        )


class GeneratedVariant(BaseModel):
    """One variant in a GeneratorOutput.variants list."""

    idx: int = Field(..., ge=0, le=9, description="0-indexed; plan caps N at 10.")
    text: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)
    profile: VariantProfileSnapshot | None = None


class GeneratorOutput(BaseModel):
    """Raw output of the generator LLM — N candidate variants of one task.

    Validation here is structural only (right count, indices in range,
    no duplicate idx, no exact-text duplicates of the original). Semantic
    quality (same difficulty? answer differs? language preserved?) is the
    judges' job — generator output that passes this schema may still get
    failed by the judges and that's normal.
    """

    variants: list[GeneratedVariant] = Field(..., min_length=2, max_length=10)

    @model_validator(mode="after")
    def _check_unique_indices(self) -> "GeneratorOutput":
        idxs = [v.idx for v in self.variants]
        if len(set(idxs)) != len(idxs):
            raise ValueError(f"duplicate idx values in variants: {idxs}")
        # Indices must form a contiguous 0..N-1 range — anything else
        # signals the LLM got confused about numbering.
        expected = set(range(len(self.variants)))
        if set(idxs) != expected:
            raise ValueError(
                f"variant idx values must be 0..{len(self.variants)-1}; got {sorted(idxs)}"
            )
        return self


class SingleGeneratorOutput(BaseModel):
    """Generator output for regenerate-single: exactly one variant."""

    variants: list[GeneratedVariant] = Field(..., min_length=1, max_length=1)


class ProfileBatchEntry(BaseModel):
    """One variant profile from profile_batch_lite (plan P2-C)."""

    idx: int = Field(..., ge=0, le=9)
    profile: VariantProfileSnapshot


class ProfileBatchLiteOutput(BaseModel):
    """Lite batch profile extraction for variants missing generator snapshots."""

    profiles: list[ProfileBatchEntry] = Field(..., min_length=1, max_length=10)


class VariantRefinementOutput(BaseModel):
    """LLM output for user-directed variant refinement."""

    content: str = Field(..., min_length=1, max_length=3000)
    answer: str | None = Field(default=None, max_length=200)


class StructuralJudgeOutput(BaseModel):
    """StructuralJudge verdict on whether a variant preserves task invariants.

    The judge takes the analyzer's invariants[] and the variant's text, and
    decides whether each invariant still holds. Plan §4.1: structural pass
    is one of three votes feeding the majority rule (with DifficultyJudge
    and SemanticJudge).
    """

    pass_: bool = Field(..., alias="pass", description="True if all invariants hold.")
    missing_invariants: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Invariants from the reference that are not preserved.",
    )
    extras: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Structural additions in the variant not present in the reference.",
    )
    score: int = Field(..., ge=0, le=10, description="0=fail, 10=perfect structural match.")
    reasoning: str = Field(..., min_length=1, max_length=500)

    model_config = {"populate_by_name": True}

    @model_validator(mode="after")
    def _check_pass_consistency(self) -> "StructuralJudgeOutput":
        # If pass=True, missing_invariants must be empty — otherwise the
        # judge contradicts itself. Score should also be ≥7 on a pass.
        if self.pass_ and self.missing_invariants:
            raise ValueError(
                "pass=true but missing_invariants is non-empty — contradiction"
            )
        if not self.pass_ and not self.missing_invariants:
            raise ValueError(
                "pass=false but missing_invariants is empty — must list what failed"
            )
        return self


class StructuralBatchVerdict(StructuralJudgeOutput):
    """Per-variant structural verdict inside a batch response (plan P3-A)."""

    idx: int = Field(..., ge=0, le=9)


class StructuralBatchOutput(BaseModel):
    """StructuralJudge batch output — one LLM call for all variants."""

    verdicts: list[StructuralBatchVerdict] = Field(..., min_length=1, max_length=10)

    @model_validator(mode="after")
    def _check_indices(self) -> "StructuralBatchOutput":
        idxs = [v.idx for v in self.verdicts]
        if len(set(idxs)) != len(idxs):
            raise ValueError(f"duplicate idx in structural batch: {idxs}")
        return self


class DifficultyJudgeOutput(BaseModel):
    """DifficultyJudge verdict — does the variant match the reference's cognitive load?

    Plan §4.2 / methodology §3. delta_estimate is a -3..+3 ordinal scale; pass
    is the derived `abs(delta) ≤ 1` rule. The judge complements the
    deterministic profile-distance check by catching semantic shifts the
    numeric axes miss (e.g. same Bloom level but added analytical step).
    """

    delta_estimate: int = Field(
        ...,
        ge=-3,
        le=3,
        description="-3=much easier, 0=comparable, +3=much harder than reference.",
    )
    pass_: bool = Field(..., alias="pass", description="True iff abs(delta_estimate) ≤ 1.")
    score: int = Field(..., ge=0, le=10, description="0=different difficulty class, 10=perfect match.")
    reasoning: str = Field(..., min_length=1, max_length=500)

    model_config = {"populate_by_name": True}

    @model_validator(mode="before")
    @classmethod
    def _derive_pass_from_delta(cls, data: object) -> object:
        # `pass` is a derived field by product contract. GigaChat sometimes
        # returns a contradictory boolean for boundary cases (`delta=+1`,
        # `pass=false`), which should not fail the whole generation pipeline.
        if isinstance(data, dict) and "delta_estimate" in data:
            try:
                delta = int(data["delta_estimate"])
            except (TypeError, ValueError):
                return data
            normalized = dict(data)
            normalized["pass"] = abs(delta) <= 1
            return normalized
        return data

    @model_validator(mode="after")
    def _check_pass_matches_delta(self) -> "DifficultyJudgeOutput":
        # pass is fully derivable from delta_estimate. Keep this validator as
        # a guard for non-dict construction paths and future schema changes.
        expected_pass = abs(self.delta_estimate) <= 1
        if self.pass_ != expected_pass:
            raise ValueError(
                f"pass={self.pass_} contradicts delta_estimate={self.delta_estimate} "
                f"(expected pass={expected_pass} since abs(delta) "
                f"{'<=' if expected_pass else '>'} 1)"
            )
        return self


class DifficultyBatchVerdict(DifficultyJudgeOutput):
    """Per-variant difficulty verdict inside a batch response (plan P3-A)."""

    idx: int = Field(..., ge=0, le=9)


class DifficultyBatchOutput(BaseModel):
    """DifficultyJudge batch output — one LLM call for all variants."""

    verdicts: list[DifficultyBatchVerdict] = Field(..., min_length=1, max_length=10)

    @model_validator(mode="after")
    def _check_indices(self) -> "DifficultyBatchOutput":
        idxs = [v.idx for v in self.verdicts]
        if len(set(idxs)) != len(idxs):
            raise ValueError(f"duplicate idx in difficulty batch: {idxs}")
        return self


class AnswerCollision(BaseModel):
    """One answer-collision report from SemanticJudge: variants that share an answer."""

    ids: list[int] = Field(..., min_length=2, max_length=10)
    answer: str = Field(..., min_length=1)


class SemanticJudgeOutput(BaseModel):
    """SemanticJudge verdict — uniqueness across all N variants.

    Plan §4.3. Unlike Structural and Difficulty (per-variant), Semantic looks
    at the whole set: are any two variants paraphrases? do any share an
    answer? are there trivial number-substitutions? The judge runs once per
    GeneratorOutput, not per variant.
    """

    duplicate_pairs: list[list[int]] = Field(
        default_factory=list,
        max_length=45,  # C(10,2) = 45 max pairs at N=10
        description="Pairs [i, j] (i<j) where formulations match >70%.",
    )
    answer_collisions: list[AnswerCollision] = Field(
        default_factory=list,
        max_length=10,
        description="Groups of variants sharing the same answer.",
    )
    trivial_copies: list[list[int]] = Field(
        default_factory=list,
        max_length=45,
        description="Pairs [i, j] differing only by single-token substitution.",
    )
    pass_: bool = Field(..., alias="pass", description="True iff all three lists are empty.")
    score: int = Field(..., ge=0, le=10)
    reasoning: str = Field(..., min_length=1, max_length=500)

    model_config = {"populate_by_name": True}

    @model_validator(mode="after")
    def _check_pass_consistency(self) -> "SemanticJudgeOutput":
        any_problems = bool(
            self.duplicate_pairs or self.answer_collisions or self.trivial_copies
        )
        if self.pass_ and any_problems:
            raise ValueError(
                "pass=true but duplicate_pairs/answer_collisions/trivial_copies non-empty"
            )
        if not self.pass_ and not any_problems:
            raise ValueError(
                "pass=false but no problems listed — must report at least one"
            )
        # Validate pair shape: each [i, j] must have exactly 2 distinct ints with i<j.
        for label, pairs in (
            ("duplicate_pairs", self.duplicate_pairs),
            ("trivial_copies", self.trivial_copies),
        ):
            for pair in pairs:
                if len(pair) != 2 or pair[0] >= pair[1]:
                    raise ValueError(
                        f"{label}: each pair must be [i, j] with i<j; got {pair}"
                    )
        return self


VOTING_DECISIONS = ("keep", "warn", "repair", "needs_review")


class VotingDecision(BaseModel):
    """Per-variant verdict combining 3 judge outputs + profile distance.

    Plan §4.4 voting rules:
      - All 3 judges pass + profile pass            → keep
      - 2/3 judges pass, no structural hard fail     → warn
      - ≤1 judge pass (or profile fail on bloom/answer_form) → repair
      - After max_retries on repair                  → needs_review

    `decision` and `reasons` are computed in pipeline/voting.py from the
    raw judge outputs; this model is the typed result, not a request shape.
    """

    variant_idx: int = Field(..., ge=0, le=9)
    decision: Literal["keep", "warn", "repair", "needs_review"]
    pass_count: int = Field(..., ge=0, le=3, description="How many of the 3 judges passed.")
    reasons: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="Human-readable reasons (joined judge reasonings) for UI display.",
    )


# --- Methodical advisor (advisory compliance) ------------------------------
#
# Decoupled, advisory-only check of a finished variant set against teacher
# methodical materials. By design there is NO "block" severity — the result
# never gates generation. Severity is a closed Literal so the LLM cannot
# invent a blocking level.

MethodicalSeverity = Literal["ok", "warn"]
MethodicalOverall = Literal["aligned", "minor_issues"]


class MethodicalNote(BaseModel):
    """One advisory observation about the variant set vs. the materials."""

    severity: MethodicalSeverity
    axis: str = Field(
        ...,
        min_length=1,
        max_length=40,
        description="Aspect checked, e.g. тема|сложность|термины|формат|критерии.",
    )
    message: str = Field(..., min_length=1, max_length=600)
    variant_indexes: list[int] = Field(
        default_factory=list,
        max_length=10,
        description="0-indexed variants this note refers to; empty = whole set.",
    )


class MethodicalAdvice(BaseModel):
    """Advisory compliance result stored in variant_sets.methodical_advice_json.

    ``status`` is ``ok`` for a successful check and ``error`` for fail-open
    (advisor unavailable). Never contains blocking verdicts — see module note.
    """

    status: Literal["ok", "error"] = "ok"
    overall: MethodicalOverall = "aligned"
    notes: list[MethodicalNote] = Field(default_factory=list, max_length=30)
    material_ids: list[int] = Field(default_factory=list, max_length=20)
    checked_at: str | None = Field(
        default=None, description="ISO-8601 timestamp set by the endpoint."
    )
    error: str | None = None

    @model_validator(mode="after")
    def _overall_matches_notes(self) -> "MethodicalAdvice":
        # On a successful check, presence of any warn note implies minor_issues;
        # keeps the badge honest. Skipped for error status (notes empty).
        if self.status == "ok":
            has_warn = any(n.severity == "warn" for n in self.notes)
            self.overall = "minor_issues" if has_warn else "aligned"
        return self
