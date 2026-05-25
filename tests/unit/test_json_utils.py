"""JSON extraction helpers used by GigaChatClient."""

from __future__ import annotations

import json

import pytest

from apps.api.llm.json_utils import (
    close_truncated_json_object,
    extract_json_object,
    normalize_json_like,
    repair_dangling_latex_commas,
    salvage_variants_array_json,
    salvage_verdicts_array_json,
)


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
def test_extract_json_object_strips_markdown_fence() -> None:
    content = '```json\n{"variants": [{"idx": 0, "text": "a", "answer": "1"}]}\n```'
    extracted = extract_json_object(content)
    data = json.loads(normalize_json_like(extracted))
    assert data["variants"][0]["idx"] == 0


@pytest.mark.fast
def test_normalize_json_like_inserts_missing_commas_between_keys() -> None:
    # Shape from live goldset e05 (GigaChat omitted comma after "text" value).
    content = """```json
{
  "variants": [
    {
      "idx": 0,
      "text": "Select the correct preposition: in, on, or at."
      "answer": "in",
      "text": "Their family vacation starts ___ August."
    }
  ]
}
```"""
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data["variants"][0]["answer"] == "in"


@pytest.mark.fast
def test_normalize_json_like_strips_latex_text_wrappers() -> None:
    content = (
        '${\\text{"delta_estimate":}\\ 2,\\ \\text{"pass":}\\ \\text{false},'
        '\\ \\text{"score":}\\ 5,\\ \\text{"reasoning":}\\ "ok"}'
    )
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data["delta_estimate"] == 2
    assert data["pass"] is False


@pytest.mark.fast
def test_normalize_json_like_strips_line_comments() -> None:
    content = """{
  "verdicts": [
    {
      "idx": 0,
      "delta_estimate": 0,  // same difficulty
      "pass": true,
      "score": 10,
      "reasoning": "ok"
    }
  ]
}"""
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data["verdicts"][0]["delta_estimate"] == 0


@pytest.mark.fast
def test_close_truncated_json_object_closes_mid_reasoning_string() -> None:
    truncated = """{
  "pass": false,
  "missing_invariants": [
    "задание включает два типа вопросов",
    "контекст бытового общения"
  ],
  "extras": [],
  "score": 3,
  "reasoning": "Один вопрос вместо двух, контекст академический"""
    repaired = normalize_json_like(close_truncated_json_object(truncated))
    data = json.loads(repaired)
    assert data["pass"] is False
    assert data["score"] == 3
    assert "Один вопрос" in data["reasoning"]


@pytest.mark.fast
def test_normalize_json_like_replaces_nbsp_between_tokens() -> None:
    content = '{"delta_estimate":\u00a02,\u00a0"pass":\u00a0false,\u00a0"score":\u00a05}'
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data == {"delta_estimate": 2, "pass": False, "score": 5}


@pytest.mark.fast
def test_salvage_variants_array_json_recovers_complete_objects() -> None:
    truncated = """```json
{
  "variants": [
    {
      "idx": 0,
      "text": "1) Task A\\n2) Task B",
      "answer": "10\\n20",
      "profile": {"steps": 4, "operations": ["сложение", "умножение"]}
    },
    {
      "idx": 1,
      "text": "1) Task C",
      "answer": "5",
      "profile": {"steps": 2, "operations": ["деление"]}
    },
    {
      "idx": 2,
      "text": "1) Task D",
      "answer": "7",
      "profile": {"steps": 3, "operations": ["вычит"""
    salvaged = salvage_variants_array_json(truncated)
    assert salvaged is not None
    assert len(salvaged["variants"]) == 2
    assert salvaged["variants"][0]["idx"] == 0
    assert salvaged["variants"][0]["answer"] == "10\n20"


@pytest.mark.fast
def test_salvage_verdicts_array_json_recovers_complete_objects() -> None:
    truncated = """```json
{
  "verdicts": [
    {"idx": 0, "pass": false, "missing_invariants": ["тема"], "extras": [], "score": 0, "reasoning": "нет"},
    {"idx": 1, "pass": true, "missing_invariants": [], "extras": [], "score": 10, "reasoning": "ok"},
    {"idx": 2, "pass": false, "missing_invariants": ["тема"], "extras": [], "score": 0, "reasoning": "обрез"""
    salvaged = salvage_verdicts_array_json(truncated)
    assert salvaged is not None
    assert len(salvaged["verdicts"]) == 2
    assert salvaged["verdicts"][1]["pass"] is True


@pytest.mark.fast
def test_extract_json_object_returns_from_first_brace_when_unclosed() -> None:
    raw = '{"variants": [{"idx": 0, "text": "x"'
    assert extract_json_object(raw).startswith('{"variants"')


@pytest.mark.fast
def test_repair_dangling_latex_commas_fixes_m03_style_glitch() -> None:
    content = """```json
{
  "variants": [
    {
      "idx": 0,
      "text": "Решите уравнение: $5x + 4 = 29$.$,
      "answer": "5",
      "profile": {"steps": 2, "operations": ["деление"], "bloom_level": "apply"}
    }
  ]
}
```"""
    scrubbed = normalize_json_like(extract_json_object(content))
    data = json.loads(scrubbed)
    assert data["variants"][0]["answer"] == "5"
    assert "29" in data["variants"][0]["text"]


@pytest.mark.fast
def test_repair_dangling_latex_commas_standalone() -> None:
    broken = '"text": "Решите: $5x + 4 = 29$.$,\n      "answer": "5"'
    fixed = repair_dangling_latex_commas(broken)
    assert '$.$,' not in fixed
    assert '29$",' in fixed
