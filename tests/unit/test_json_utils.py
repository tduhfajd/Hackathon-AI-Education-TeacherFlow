"""JSON extraction helpers used by GigaChatClient."""

from __future__ import annotations

import json

import pytest

from apps.api.llm.json_utils import extract_json_object, strip_trailing_commas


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
    scrubbed = strip_trailing_commas(extracted)
    data = json.loads(scrubbed)
    assert data["answer"] == "ok"
