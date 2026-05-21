"""Generator — produces N variants of one reference task.

Day 3 deliverable. Input: original task text + analyzer profile + N.
Output: GeneratorOutput (list of N variants). Validation here is
structural; the judges (Day 3 PR #13-#15) decide semantic quality.

Schema validation rejects:
  - duplicate or non-contiguous idx values
  - N outside 2..10 (plan §1.2 cap)
  - empty text/answer

Backend selection mirrors analyzer.py: fake (canned fixture for unit
tests), recorded (cassette replay for CI), closerouter (dev iteration),
gigachat (production hot-path — Day 3+).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from apps.api.llm.base import LLMError
from apps.api.llm.closerouter_client import CloseRouterClient
from apps.api.llm.gigachat_client import GigaChatClient
from apps.api.llm.recorded_client import RecordedLLMClient
from apps.api.pipeline.schemas import (
    AnalyzerOutput,
    GeneratedVariant,
    GeneratorOutput,
    SingleGeneratorOutput,
)

PROMPT_NAME = "generator"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "prompts" / "fixtures" / PROMPT_NAME


def generate(
    *,
    task_text: str,
    expected_answer: str,
    profile: AnalyzerOutput,
    n_variants: int,
    fixture_id: str,
    request_id: str | None = None,
) -> GeneratorOutput:
    """Generate `n_variants` variants of `task_text` preserving `profile`.

    Live backends substitute task_text, expected_answer, profile_json,
    n_variants into the prompt template. Fake/recorded backends ignore
    those args and replay from disk.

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
        return _load_fixture(cassette_key)

    if backend == "recorded":
        client = RecordedLLMClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=GeneratorOutput,
            request_id=request_id,
        )

    if backend == "closerouter":
        client = CloseRouterClient()
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=GeneratorOutput,
            request_id=request_id,
            variables={
                "task_text": task_text,
                "expected_answer": expected_answer,
                "profile_json": profile.model_dump_json(indent=2),
                "n_variants": str(n_variants),
            },
        )

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_GENERATOR", os.environ.get("GIGACHAT_MODEL_PRO", "GigaChat-2-Pro"))
        )
        return client.call(
            prompt=PROMPT_NAME,
            fixture_id=cassette_key,
            schema=GeneratorOutput,
            request_id=request_id,
            variables={
                "task_text": task_text,
                "expected_answer": expected_answer,
                "profile_json": profile.model_dump_json(indent=2),
                "n_variants": str(n_variants),
            },
        )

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
        return GeneratedVariant(idx=variant_idx, text=src.text, answer=src.answer)

    if backend == "recorded":
        client = RecordedLLMClient()
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=f"{fixture_id}_n1_v{variant_idx}",
            schema=SingleGeneratorOutput,
            request_id=request_id,
        )
        v = out.variants[0]
        return GeneratedVariant(idx=variant_idx, text=v.text, answer=v.answer)

    if backend == "closerouter":
        client = CloseRouterClient()
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=f"{fixture_id}_n1_v{variant_idx}",
            schema=SingleGeneratorOutput,
            request_id=request_id,
            variables={
                "task_text": task_text,
                "expected_answer": expected_answer,
                "profile_json": profile.model_dump_json(indent=2),
                "n_variants": "1",
            },
        )
        v = out.variants[0]
        return GeneratedVariant(idx=variant_idx, text=v.text, answer=v.answer)

    if backend == "gigachat":
        client = GigaChatClient(
            model=os.environ.get("GIGACHAT_MODEL_GENERATOR", os.environ.get("GIGACHAT_MODEL_PRO", "GigaChat-2-Pro"))
        )
        out = client.call(
            prompt=PROMPT_NAME,
            fixture_id=f"{fixture_id}_n1_v{variant_idx}",
            schema=SingleGeneratorOutput,
            request_id=request_id,
            variables={
                "task_text": task_text,
                "expected_answer": expected_answer,
                "profile_json": profile.model_dump_json(indent=2),
                "n_variants": "1",
            },
        )
        v = out.variants[0]
        return GeneratedVariant(idx=variant_idx, text=v.text, answer=v.answer)

    raise LLMError(f"unknown LLM_BACKEND: {backend!r}")
