"""JSON extraction helpers for LLM chat responses.

Models sometimes wrap JSON in markdown fences, append commentary after the
object, or emit JavaScript-like numeric signs (`+1`). These helpers extract the
first balanced `{...}` block and normalize the common almost-JSON shapes before
`json.loads`.
"""

from __future__ import annotations

import json
import re
from typing import Any


def strip_markdown_json_fence(content: str) -> str:
    """Remove optional ```json / ``` wrappers around an LLM payload."""
    s = content.strip()
    if not s.startswith("```"):
        return s
    lines = s.splitlines()
    if lines and lines[0].lstrip().startswith("```"):
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def insert_missing_commas_between_properties(s: str) -> str:
    """Insert commas when the model omits them between JSON object entries.

    GigaChat sometimes returns::

        "text": "…"
        "answer": "in"

    which is invalid JSON but easy to repair when the gap is outside strings.
    """
    out: list[str] = []
    in_string = False
    escape = False
    string_open_i = 0
    i = 0
    while i < len(s):
        c = s[i]
        if escape:
            out.append(c)
            escape = False
            i += 1
            continue
        if c == "\\" and in_string:
            out.append(c)
            escape = True
            i += 1
            continue
        if c == '"':
            if in_string:
                j = string_open_i - 1
                while j >= 0 and s[j] in " \t\n\r":
                    j -= 1
                is_value = j >= 0 and s[j] == ":"
                out.append(c)
                if is_value:
                    k = i + 1
                    while k < len(s) and s[k] in " \t\n\r":
                        k += 1
                    if k < len(s) and s[k] == '"':
                        out.append(",")
                in_string = False
            else:
                in_string = True
                string_open_i = i
                out.append(c)
            i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


def extract_json_object(content: str) -> str:
    """Return the first balanced top-level JSON object found in `content`.

    Falls back to `content.strip()` if no balanced object is found; the
    subsequent `json.loads` then surfaces a clean parse error.
    """
    s = strip_markdown_json_fence(content)
    start = s.find("{")
    if start == -1:
        return s

    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(s)):
        c = s[i]
        if escape:
            escape = False
            continue
        if c == "\\" and in_string:
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[start : i + 1]
    return s[start:]


def salvage_variants_array_json(content: str) -> dict[str, Any] | None:
    """Extract complete variant objects from a truncated generator payload.

    When ``max_tokens`` cuts off mid-array, ``close_truncated_json_object`` may
    still fail if the cut lands inside a long ``text`` string. This walks the
    ``variants`` array and keeps only fully balanced ``{...}`` elements.
    """
    s = strip_markdown_json_fence(content)
    key = '"variants"'
    key_at = s.find(key)
    if key_at == -1:
        return None
    bracket = s.find("[", key_at)
    if bracket == -1:
        return None

    variants: list[Any] = []
    i = bracket + 1
    length = len(s)
    while i < length:
        while i < length and s[i] in " \t\n\r,":
            i += 1
        if i >= length or s[i] == "]":
            break
        if s[i] != "{":
            break
        depth = 0
        in_string = False
        escape = False
        start_obj = i
        for j in range(i, length):
            c = s[j]
            if escape:
                escape = False
                continue
            if c == "\\" and in_string:
                escape = True
                continue
            if c == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    chunk = s[start_obj : j + 1]
                    try:
                        variants.append(
                            json.loads(normalize_json_like(chunk))
                        )
                    except json.JSONDecodeError:
                        return None
                    i = j + 1
                    break
        else:
            break

    if len(variants) < 2:
        return None
    return {"variants": variants}


def salvage_verdicts_array_json(content: str) -> dict[str, Any] | None:
    """Extract complete batch-judge verdict objects from a truncated payload."""
    s = strip_markdown_json_fence(content)
    key = '"verdicts"'
    key_at = s.find(key)
    if key_at == -1:
        return None
    bracket = s.find("[", key_at)
    if bracket == -1:
        return None

    verdicts: list[Any] = []
    i = bracket + 1
    length = len(s)
    while i < length:
        while i < length and s[i] in " \t\n\r,":
            i += 1
        if i >= length or s[i] == "]":
            break
        if s[i] != "{":
            break
        depth = 0
        in_string = False
        escape = False
        start_obj = i
        for j in range(i, length):
            c = s[j]
            if escape:
                escape = False
                continue
            if c == "\\" and in_string:
                escape = True
                continue
            if c == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    chunk = s[start_obj : j + 1]
                    try:
                        verdicts.append(json.loads(normalize_json_like(chunk)))
                    except json.JSONDecodeError:
                        return None
                    i = j + 1
                    break
        else:
            break

    if not verdicts:
        return None
    return {"verdicts": verdicts}


def close_truncated_json_object(content: str) -> str:
    """Close a JSON object the model cut off mid-string or mid-brace.

    GigaChat sometimes exhausts the completion budget inside ``reasoning``,
    leaving valid-looking keys but no closing quote/brackets. Closing the
    open string and any unclosed ``{``/``[`` lets ``json.loads`` succeed so
    the pipeline can treat the verdict as ``pass: false`` and run repair
    instead of failing the whole job.
    """
    s = strip_markdown_json_fence(content)
    start = s.find("{")
    if start == -1:
        return s
    body = s[start:]
    in_string = False
    escape = False
    stack: list[str] = []
    for c in body:
        if escape:
            escape = False
            continue
        if c == "\\" and in_string:
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if c == "{":
            stack.append("}")
        elif c == "[":
            stack.append("]")
        elif c in "}]" and stack and c == stack[-1]:
            stack.pop()
    out = body
    if in_string:
        out += '"'
    out += "".join(reversed(stack))
    return out


def strip_trailing_commas(s: str) -> str:
    """Remove `,` immediately before `}` or `]`, ignoring string contents."""
    out: list[str] = []
    in_string = False
    escape = False
    for i, c in enumerate(s):
        if escape:
            out.append(c)
            escape = False
            continue
        if c == "\\" and in_string:
            out.append(c)
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            out.append(c)
            continue
        if not in_string and c == ",":
            j = i + 1
            while j < len(s) and s[j] in " \t\n\r":
                j += 1
            if j < len(s) and s[j] in "}]":
                continue
        out.append(c)
    return "".join(out)


def strip_plus_signs_from_numbers(s: str) -> str:
    """Turn JSON-adjacent `+1` numeric literals into valid JSON `1`.

    JSON allows negative numeric literals but not an explicit plus sign. LLMs
    often copy rubric notation such as `+1` into fields like `delta_estimate`.
    This normalizer only touches plus signs outside strings when they appear
    where a JSON value can start: after `:`, `,`, `[` or `{`.
    """
    out: list[str] = []
    in_string = False
    escape = False
    last_significant = ""
    i = 0
    while i < len(s):
        c = s[i]
        if escape:
            out.append(c)
            escape = False
            i += 1
            continue
        if c == "\\" and in_string:
            out.append(c)
            escape = True
            i += 1
            continue
        if c == '"':
            in_string = not in_string
            out.append(c)
            i += 1
            continue
        if in_string:
            out.append(c)
            i += 1
            continue

        if c == "+" and last_significant in {":", ",", "[", "{"}:
            j = i + 1
            if j < len(s) and (s[j].isdigit() or s[j] == "."):
                i += 1
                continue

        out.append(c)
        if c not in " \t\n\r":
            last_significant = c
        i += 1
    return "".join(out)


def escape_control_chars_in_strings(s: str) -> str:
    """Escape raw control characters that LLMs sometimes place in strings.

    JSON permits whitespace between tokens, but inside a string newlines, tabs
    and other control characters must be escaped. UI error banners often render
    these as harmless spaces or line wraps, so they are hard to spot.
    """
    out: list[str] = []
    in_string = False
    escape = False
    for c in s:
        if escape:
            out.append(c)
            escape = False
            continue
        if c == "\\" and in_string:
            out.append(c)
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            out.append(c)
            continue
        if in_string and ord(c) < 0x20:
            if c == "\n":
                out.append("\\n")
            elif c == "\r":
                out.append("\\r")
            elif c == "\t":
                out.append("\\t")
            else:
                out.append(" ")
            continue
        out.append(c)
    return "".join(out)


def repair_dangling_latex_commas(s: str) -> str:
    """Fix GigaChat glitch ``$29$.$,`` before the next JSON key (unclosed string)."""
    return re.sub(
        r'(\$[^"\n]*\$)\.\$?,(\s*"\s*\w+)',
        r'\1",\2',
        s,
    )


def strip_latex_json_noise(s: str) -> str:
    """Unwrap LaTeX ``\\text{...}`` wrappers GigaChat sometimes emits around JSON keys."""
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    s = s.replace("\\_", "_")
    s = re.sub(r"\$\$?", "", s)
    # ``:\ 2`` / ``:\ false`` left over after \\text{} removal.
    s = re.sub(r"\\\s+", " ", s)
    return s


def strip_line_comments(s: str) -> str:
    """Remove ``//`` line comments outside JSON strings.

    Batch judges on GigaChat sometimes annotate fields with ``// …`` which is
    invalid JSON but easy to strip when we are outside quoted strings.
    """
    out: list[str] = []
    in_string = False
    escape = False
    i = 0
    while i < len(s):
        c = s[i]
        if escape:
            out.append(c)
            escape = False
            i += 1
            continue
        if c == "\\" and in_string:
            out.append(c)
            escape = True
            i += 1
            continue
        if c == '"':
            in_string = not in_string
            out.append(c)
            i += 1
            continue
        if not in_string and c == "/" and i + 1 < len(s) and s[i + 1] == "/":
            while i < len(s) and s[i] not in "\n\r":
                i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


def normalize_unicode_spaces(s: str) -> str:
    """Replace non-standard Unicode spaces with regular ASCII spaces.

    JSON only recognizes ASCII space, tab, CR and LF as whitespace. GigaChat
    occasionally emits NBSP-like spaces between object tokens, which look fine
    in the UI but fail `json.loads`.
    """
    return (
        s.replace("\u00a0", " ")
        .replace("\u202f", " ")
        .replace("\u2007", " ")
        .replace("\ufeff", "")
    )


def normalize_json_like(s: str) -> str:
    """Apply safe normalizations for common LLM JSON response mistakes."""
    s = repair_dangling_latex_commas(s)
    s = strip_latex_json_noise(s)
    s = strip_line_comments(s)
    s = normalize_unicode_spaces(s)
    s = insert_missing_commas_between_properties(s)
    return strip_plus_signs_from_numbers(
        strip_trailing_commas(escape_control_chars_in_strings(s))
    )
