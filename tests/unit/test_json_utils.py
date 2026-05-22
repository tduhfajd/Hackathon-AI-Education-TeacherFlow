"""JSON extraction helpers used by GigaChatClient."""

from __future__ import annotations

import json

import pytest

from apps.api.llm.json_utils import extract_json_object, normalize_json_like


@pytest.mark.fast
@pytest.mark.parametrize(
    "content",
    [
        '{"answer": "ok"}',
        '```json\n{"answer": "ok"}\n```',
        '```json\n{"answer": "ok"}\n```\n\nПересмотрю: 54÷6=9 (без остатка ✓).',
        '{"answer": "ok"}\n\nДополнительно: всё корректно.',
        '```json\n{"answer": "ok", "reasoning": "формат {a/b} от c сохранён"}\n```\n\nКомментарий.',
        '```json\n{"answer": "ok", "score": 9,}\n```',
        '```json\n{"answer": "ok", "items": [1, 2, 3,]}\n```',
        '```json\n{"answer": "ok", "reasoning": "a, b, c",}\n```',
    ],
)
def test_extract_json_object_parses_llm_shapes(content: str) -> None:
    extracted = extract_json_object(content)
    scrubbed = normalize_json_like(extracted)
    data = json.loads(scrubbed)
    assert data["answer"] == "ok"


@pytest.mark.fast
def test_normalize_json_like_strips_plus_signed_numbers() -> None:
    content = '```json\n{"delta_estimate": +1, "items": [+2, -3], "reasoning": "delta=+1"}\n```'
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data == {
        "delta_estimate": 1,
        "items": [2, -3],
        "reasoning": "delta=+1",
    }


@pytest.mark.fast
def test_normalize_json_like_escapes_raw_newlines_inside_strings() -> None:
    content = '{"delta_estimate": 2, "pass": false, "reasoning": "line one\nline two"}'
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data["reasoning"] == "line one\nline two"


@pytest.mark.fast
def test_normalize_json_like_replaces_nbsp_between_tokens() -> None:
    content = '{"delta_estimate":\u00a02,\u00a0"pass":\u00a0false,\u00a0"score":\u00a05}'
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data == {"delta_estimate": 2, "pass": False, "score": 5}
