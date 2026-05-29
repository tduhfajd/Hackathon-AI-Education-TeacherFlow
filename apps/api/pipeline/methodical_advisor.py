"""Methodical advisor — advisory compliance of a variant set vs. materials.

Decoupled, advisory-only LLM step (spec: `.planning/2026-05-29-methodical-
materials.md`). Mirrors the SemanticJudge pattern (`judges/semantic.py`): one
call per set, backend-dispatched (fake/recorded/gigachat), cassette key is
`{fixture_id}_n{N}`. NOT part of the generation hot path — invoked by the
decoupled POST /variant_sets/{id}/methodical-check endpoint, which wraps any
LLMError into a fail-open `MethodicalAdvice(status="error")`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from pydantic import BaseModel, Field

from apps.api.llm.base import LLMError
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.schemas import GeneratorOutput, MethodicalAdvice

PROMPT_NAME = "methodical_advisor"
REFERENCE_PROMPT_NAME = "methodical_reference"
_FIXTURES_ROOT = Path(__file__).resolve().parent.parent / "prompts" / "fixtures"
FIXTURES_DIR = _FIXTURES_ROOT / PROMPT_NAME
REFERENCE_FIXTURES_DIR = _FIXTURES_ROOT / REFERENCE_PROMPT_NAME

# Keep prompt length bounded — long materials are truncated at upload time, but
# also cap here defensively before sending to the LLM.
_MATERIAL_TEXT_CAP = 6000


class MaterialContext(BaseModel):
    """Minimal material payload sent to the advisor LLM."""

    title: str
    material_type: str = Field(alias="type", serialization_alias="type")
    text: str

    model_config = {"populate_by_name": True}


def methodical_advice(
    *,
    reference_text: str,
    variants: GeneratorOutput,
    materials: list[MaterialContext],
    fixture_id: str,
    request_id: str | None = None,
) -> MethodicalAdvice:
    """Advise whether the variant set aligns with the given materials.

    Fake/recorded backends ignore the inputs and replay from disk —
    `fixture_id` + N form the cassette key. Raises LLMError on missing fixture
    or unknown backend; the caller is responsible for fail-open handling.
    """
    backend = os.environ.get("LLM_BACKEND", "fake")
    cassette_key = f"{fixture_id}_n{len(variants.variants)}"

    if backend == "fake":
        return _load_fixture(cassette_key)

    materials_json = json.dumps(
        [
            {
                "title": m.title,
                "type": m.material_type,
                "text": m.text[:_MATERIAL_TEXT_CAP],
            }
            for m in materials
        ],
        ensure_ascii=False,
        indent=2,
    )

    if backend == "recorded":
        client = RecordedLLMClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=MethodicalAdvice,
            request_id=request_id,
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get(
                "GIGACHAT_MODEL_JUDGE",
                os.environ.get("GIGACHAT_MODEL_LITE", "GigaChat-2"),
            )
        )
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=MethodicalAdvice,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "variants_json": variants.model_dump_json(indent=2),
                "materials_json": materials_json,
            },
        )

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def methodical_reference_advice(
    *,
    reference_text: str,
    materials: list[MaterialContext],
    fixture_id: str,
    request_id: str | None = None,
) -> MethodicalAdvice:
    """Advise whether the REFERENCE task (эталон) aligns with the materials.

    Reference-first contour used while preparing the эталон, before generation
    (spec: `.planning/2026-05-29-methodical-materials.md`). Mirrors
    ``methodical_advice`` but the subject is the reference text only — no
    variants. Cassette key is ``{fixture_id}_ref``. Raises LLMError on missing
    fixture or unknown backend; the caller handles fail-open.
    """
    backend = os.environ.get("LLM_BACKEND", "fake")
    cassette_key = f"{fixture_id}_ref"

    if backend == "fake":
        return _load_fixture(cassette_key, REFERENCE_FIXTURES_DIR)

    materials_json = json.dumps(
        [
            {
                "title": m.title,
                "type": m.material_type,
                "text": m.text[:_MATERIAL_TEXT_CAP],
            }
            for m in materials
        ],
        ensure_ascii=False,
        indent=2,
    )

    if backend == "recorded":
        client = RecordedLLMClient()
        return client.call(
            prompt=REFERENCE_PROMPT_NAME,
            fixture_id=cassette_key,
            schema=MethodicalAdvice,
            request_id=request_id,
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get(
                "GIGACHAT_MODEL_JUDGE",
                os.environ.get("GIGACHAT_MODEL_LITE", "GigaChat-2"),
            )
        )
        return client.call(
            prompt=REFERENCE_PROMPT_NAME,
            fixture_id=cassette_key,
            schema=MethodicalAdvice,
            request_id=request_id,
            variables={
                "reference_text": reference_text,
                "materials_json": materials_json,
            },
        )

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")


def _load_fixture(
    cassette_key: str, fixtures_dir: Path = FIXTURES_DIR
) -> MethodicalAdvice:
    path = fixtures_dir / f"{cassette_key}.json"
    if not path.exists():
        raise LLMError(
            f"MethodicalAdvisor fixture missing: {path}. Available fixtures: "
            f"{sorted(p.stem for p in fixtures_dir.glob('*.json'))}"
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw.pop("_meta", None)
    return MethodicalAdvice.model_validate(raw)
