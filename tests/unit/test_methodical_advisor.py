"""Methodical advisor adapter + MethodicalAdvice schema (T5)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from apps.api.llm.base import LLMError
from apps.api.pipeline.methodical_advisor import (
    MaterialContext,
    methodical_advice,
    methodical_reference_advice,
)
from apps.api.pipeline.schemas import (
    GeneratedVariant,
    GeneratorOutput,
    MethodicalAdvice,
    MethodicalNote,
)


def _variants(n: int = 3) -> GeneratorOutput:
    return GeneratorOutput(
        variants=[
            GeneratedVariant(idx=i, text=f"text {i}", answer=str(i + 1))
            for i in range(n)
        ]
    )


def _materials() -> list[MaterialContext]:
    return [MaterialContext(title="Методичка", material_type="methodichka", text="...")]


@pytest.mark.fast
def test_fake_backend_loads_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    advice = methodical_advice(
        reference_text="ref",
        variants=_variants(3),
        materials=_materials(),
        fixture_id="demo-math",
    )
    assert advice.status == "ok"
    assert advice.overall == "minor_issues"
    assert advice.notes
    assert {n.severity for n in advice.notes} <= {"ok", "warn"}


@pytest.mark.fast
def test_missing_fixture_raises_llm_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    with pytest.raises(LLMError):
        methodical_advice(
            reference_text="ref",
            variants=_variants(3),
            materials=_materials(),
            fixture_id="no-such-fixture",
        )


@pytest.mark.fast
def test_reference_fake_backend_loads_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    advice = methodical_reference_advice(
        reference_text="Решите пропорцию: 3/4 = x/8.",
        materials=_materials(),
        fixture_id="demo-math",
    )
    assert advice.status == "ok"
    assert advice.overall == "minor_issues"
    assert advice.notes
    # Reference fixtures never carry variant indexes — there are no variants.
    assert all(n.variant_indexes == [] for n in advice.notes)


@pytest.mark.fast
def test_reference_missing_fixture_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    with pytest.raises(LLMError):
        methodical_reference_advice(
            reference_text="ref",
            materials=_materials(),
            fixture_id="no-such-fixture",
        )


@pytest.mark.fast
def test_note_severity_rejects_block() -> None:
    # The closed Literal guarantees the LLM can never emit a blocking verdict.
    with pytest.raises(ValidationError):
        MethodicalNote(severity="block", axis="тема", message="x")


@pytest.mark.fast
def test_overall_recomputed_from_notes() -> None:
    warn = MethodicalAdvice(
        status="ok",
        notes=[MethodicalNote(severity="warn", axis="тема", message="m")],
    )
    assert warn.overall == "minor_issues"

    ok = MethodicalAdvice(
        status="ok",
        notes=[MethodicalNote(severity="ok", axis="тема", message="m")],
    )
    assert ok.overall == "aligned"

    empty = MethodicalAdvice(status="ok", notes=[])
    assert empty.overall == "aligned"
