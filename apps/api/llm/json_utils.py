"""JSON extraction helpers for LLM chat responses.

Models sometimes wrap JSON in markdown fences or append commentary after the
object. These helpers extract the first balanced `{...}` block and normalize
trailing commas before `json.loads`.
"""

from __future__ import annotations


def extract_json_object(content: str) -> str:
    """Return the first balanced top-level JSON object found in `content`.

    Falls back to `content.strip()` if no balanced object is found; the
    subsequent `json.loads` then surfaces a clean parse error.
    """
    s = content.strip()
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
    return s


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
