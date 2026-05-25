"""Analyzer — extracts difficulty profile from a single task.

Day 2 deliverable. Wraps the LLM call so callers pass `task_text` directly
instead of constructing prompts themselves. The schema validation
(AnalyzerOutput cross-axis rules) catches the common subject-extension
mistakes the LLM makes — e.g. setting `numeric_range_class` on an english
task — and on GigaChat the client retries once on validation failure.

Backend selection:
  - LLM_BACKEND=recorded — cassette replay for CI when no live key
  - LLM_BACKEND=fake     — default; reads the canned fixture
  - LLM_BACKEND=gigachat — production hot-path + local prompt iteration

The fixture loaded under LLM_BACKEND=fake includes a `_meta` block we
strip before validation — it carries provenance (source_fixture, task_text,
expected_answer) that helps debugging but isn't part of the schema.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.fake_client import FakeLLMClient
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.profile_context import apply_task_subject_context
from apps.api.pipeline.schemas import AnalyzerOutput
from apps.api.subjects.pack import build_subject_pack_json

PROMPT_NAME = "analyzer"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "prompts" / "fixtures" / PROMPT_NAME


def analyze_reference(
    *,
    task_text: str,
    fixture_id: str,
    cached_profile: dict | None = None,
    request_id: str | None = None,
    task_subject: str | None = None,
    grade_level: int | None = None,
    course_slug: str | None = None,
) -> tuple[AnalyzerOutput, bool]:
    """Analyze reference task, optionally reusing `tasks.analyzed_json` (plan P1-A).

    Returns `(profile, cache_hit)`.
    """
    if cached_profile:
        try:
            profile = AnalyzerOutput.model_validate(cached_profile)
            return (
                apply_task_subject_context(
                    profile,
                    task_subject=task_subject,
                    grade_level=grade_level,
                    course_slug=course_slug,
                ),
                True,
            )
        except Exception:
            pass
    profile = analyze(
        task_text=task_text,
        fixture_id=fixture_id,
        request_id=request_id,
        task_subject=task_subject,
        grade_level=grade_level,
        course_slug=course_slug,
    )
    return profile, False


def analyze(
    *,
    task_text: str,
    fixture_id: str,
    request_id: str | None = None,
    task_subject: str | None = None,
    grade_level: int | None = None,
    course_slug: str | None = None,
) -> AnalyzerOutput:
    """Run the analyzer on `task_text` and return a validated profile.

    `fixture_id` is the cassette/fixture key — for live backends it's
    used to name the recorded response and trace logs; for fake/recorded
    backends it's the lookup key.
    """
    backend = os.environ.get("LLM_BACKEND", "fake")

    if backend == "fake":
        # Static fixture — _meta is strippable provenance.
        profile = _load_fixture(fixture_id)
    elif backend == "recorded":
        client = RecordedLLMClient()
        profile = client.call(
            prompt=PROMPT_NAME,
            fixture_id=fixture_id,
            schema=AnalyzerOutput,
            request_id=request_id,
        )
    elif backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_ANALYZER", os.environ.get("GIGACHAT_MODEL_PRO", "GigaChat-2-Pro"))
        )
        profile = client.call(
            prompt=PROMPT_NAME,
            fixture_id=fixture_id,
            schema=AnalyzerOutput,
            request_id=request_id,
            variables=_analyzer_prompt_variables(
                task_text=task_text,
                task_subject=task_subject,
                grade_level=grade_level,
                course_slug=course_slug,
            ),
        )
    else:
        raise LLMError(f"unknown LLM_BACKEND: {backend!r}")

    profile = apply_task_subject_context(
        profile,
        task_subject=task_subject,
        grade_level=grade_level,
        course_slug=course_slug,
    )
    profile = _trim_invariants_for_simple_tasks(profile, task_text=task_text)
    return _strip_task_literal_numbers_from_invariants(profile, task_text=task_text)


def _strip_task_literal_numbers_from_invariants(
    profile: AnalyzerOutput,
    *,
    task_text: str,
) -> AnalyzerOutput:
    """Remove reference-task digits from invariants — variants must change numbers."""
    task_numbers = set(re.findall(r"\b\d+\b", task_text))
    if not task_numbers or not profile.invariants:
        return profile

    cleaned: list[str] = []
    for inv in profile.invariants:
        inv_numbers = set(re.findall(r"\b\d+\b", inv))
        if inv_numbers & task_numbers:
            generalized = inv
            for num in sorted(inv_numbers & task_numbers, key=len, reverse=True):
                generalized = re.sub(rf"\b{re.escape(num)}\b", "", generalized)
            generalized = re.sub(r"\s{2,}", " ", generalized)
            generalized = re.sub(r"\s*([,—–-])\s*", r"\1 ", generalized).strip(" ,—–-")
            if len(generalized) >= 12:
                cleaned.append(generalized)
            continue
        cleaned.append(inv)

    if not cleaned:
        cleaned = [profile.invariants[0]]
    return profile.model_copy(update={"invariants": cleaned[:5]})


def _invariant_anchored_in_task(invariant: str, task_text: str) -> bool:
    """Keep only invariants whose probe word appears in the original task."""
    words = re.findall(r"[а-яёa-z0-9/]+", invariant.lower(), flags=re.UNICODE)
    probes = [w for w in words if len(w) >= 5 and w not in {"задание", "формат", "ожидается", "инвариант"}]
    if not probes:
        return True
    task_lower = task_text.lower()
    return any(p in task_lower for p in probes)


def _trim_invariants_for_simple_tasks(
    profile: AnalyzerOutput,
    *,
    task_text: str,
) -> AnalyzerOutput:
    """Drop hallucinated invariants on short tasks (breaks structural judge)."""
    task_lower = task_text.lower()
    short_algorithm = profile.steps <= 3 and (
        profile.subject == "informatics"
        or "сколько шагов" in task_lower
        or "алгоритм" in task_lower
    )
    if profile.steps != 1 and not short_algorithm:
        return profile
    anchored = [inv for inv in profile.invariants if _invariant_anchored_in_task(inv, task_text)]
    if not anchored and profile.invariants:
        anchored = [profile.invariants[0]]
    return profile.model_copy(update={"invariants": anchored[:3]})


def _analyzer_prompt_variables(
    *,
    task_text: str,
    task_subject: str | None,
    grade_level: int | None,
    course_slug: str | None,
) -> dict[str, str]:
    pack = build_subject_pack_json(
        task_subject=task_subject,
        grade_level=grade_level,
        course_slug=course_slug,
    )
    hint = (task_subject or "").strip().lower() or "не задан"
    return {
        "task_text": task_text,
        "subject_pack": pack,
        "task_subject_hint": hint,
    }


def _load_fixture(fixture_id: str) -> AnalyzerOutput:
    path = FIXTURES_DIR / f"{fixture_id}.json"
    if not path.exists():
        raise LLMError(
            f"Analyzer fixture missing: {path}. Available fixtures: "
            f"{sorted(p.stem for p in FIXTURES_DIR.glob('*.json'))}"
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_meta", None)
    return AnalyzerOutput.model_validate(raw)


def get_fixture_task_text(fixture_id: str) -> str:
    """Pull `_meta.task_text` from a fake fixture — used by the eval script."""
    path = FIXTURES_DIR / f"{fixture_id}.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    text = (raw.get("_meta") or {}).get("task_text")
    if not text:
        raise LLMError(
            f"Fixture {fixture_id} missing _meta.task_text — required for live runs."
        )
    return text
