"""Pipeline schemas — Pydantic v2 models that LLM responses validate against.

Day 2 lands the AnalyzerOutput. GeneratorOutput, judge schemas, etc.
follow on Days 3–6.

Source of truth: `instructions-and-cases/docs/difficulty-methodology.md` §2.
The analyzer extracts a difficulty profile of 5 base axes + subject-specific
extensions (math: numeric_range_class, solution_uniqueness; english: cefr_level,
grammar_targets).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

# Source of truth for axis enums — referenced by judge schemas later.
SUBJECTS = ("math", "english", "unknown")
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

    subject: Literal["math", "english", "unknown"]
    steps: int = Field(..., ge=1, le=20, description="Atomic solution steps.")
    operations: list[str] = Field(..., min_length=1, max_length=10)
    bloom_level: Literal["remember", "understand", "apply", "analyze", "evaluate", "create"]
    lexical_complexity: Literal["A1", "A2", "B1", "B2", "C1"]
    answer_form: Literal["число", "выражение", "список", "текст", "выбор"]

    # Math-specific — required if subject == 'math', null otherwise.
    numeric_range_class: (
        Literal["int_0_10", "int_0_100", "int_100_1000", "fractions", "decimals", "negative", "mixed"]
        | None
    ) = None
    solution_uniqueness: Literal["unique", "multiple", "parametric"] | None = None

    # English-specific — required if subject == 'english', null otherwise.
    cefr_level: Literal["A1", "A2", "B1", "B2", "C1"] | None = None
    grammar_targets: list[str] | None = None

    @model_validator(mode="after")
    def _check_subject_extensions(self) -> "AnalyzerOutput":
        # subject=unknown means we couldn't classify — both extension blocks
        # must be null (we can't trust either set of fields).
        if self.subject == "math":
            if self.numeric_range_class is None or self.solution_uniqueness is None:
                raise ValueError(
                    "subject=math requires numeric_range_class and solution_uniqueness"
                )
            if self.cefr_level is not None or self.grammar_targets is not None:
                raise ValueError(
                    "subject=math: cefr_level and grammar_targets must be null"
                )
        elif self.subject == "english":
            if self.cefr_level is None or self.grammar_targets is None:
                raise ValueError(
                    "subject=english requires cefr_level and grammar_targets"
                )
            if self.numeric_range_class is not None or self.solution_uniqueness is not None:
                raise ValueError(
                    "subject=english: numeric_range_class and solution_uniqueness must be null"
                )
        else:  # unknown
            if any(
                v is not None
                for v in (
                    self.numeric_range_class,
                    self.solution_uniqueness,
                    self.cefr_level,
                    self.grammar_targets,
                )
            ):
                raise ValueError(
                    "subject=unknown: all subject-specific fields must be null"
                )
        return self
