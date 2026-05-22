"""JSON extraction helpers for LLM chat responses.

Models sometimes wrap JSON in markdown fences, append commentary after the
object, or emit JavaScript-like numeric signs (`+1`). These helpers extract the
first balanced `{...}` block and normalize the common almost-JSON shapes before
`json.loads`.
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
    return strip_plus_signs_from_numbers(
        strip_trailing_commas(
            escape_control_chars_in_strings(normalize_unicode_spaces(s))
        )
    )
