"""Wrap caret-style math (x^2 - 3x + 1 = 0) in $...$ for KaTeX render and PDF export."""

from __future__ import annotations

import re
from collections.abc import Callable

# Quadratic / power equations without $ (GigaChat often omits delimiters).
# Covers …= 0 and simple x^2 = 49 style roots tasks.
_POLY_EQ_RE = re.compile(
    r"(?<!\$)"
    r"("
    r"\d*\s*[a-zA-Z]"
    r"(?:\s*\^\s*\{?\d+\}?|\^{?\d+})?"
    r"(?:\s*[-+−]\s*(?:\d+\s*[a-zA-Z](?:\s*\^\s*\{?\d+\}?)?|\d+))*"
    r"\s*=\s*-?\d+(?:\.\d+)?"
    r")"
    r"(?!\$)",
)

_DISCRIMINANT_RE = re.compile(
    r"(?<!\$)(D\s*=\s*b\s*\^?\{?2\}?\s*[-+−]\s*4\s*ac)(?!\$)",
    re.IGNORECASE,
)


def _wrap_inline(match: re.Match[str]) -> str:
    body = match.group(1).strip()
    if body.startswith("$") and body.endswith("$"):
        return body
    return f"${body}$"


# JSON treats \f \t \b \n … as control chars — GigaChat often emits "\frac" unescaped.
_JSON_LATEX_REPAIRS: tuple[tuple[str, str], ...] = (
    ("\x0crac", r"\frac"),
    ("\x09imes", r"\times"),
    ("\x09heta", r"\theta"),
    ("\x09ext{", r"\text{"),
    ("\x0dight", r"\right"),
    ("\x08eta", r"\beta"),
    ("\x08egin{", r"\begin"),
    ("\x0aeq", r"\neq"),
)

# Bare \frac{…}{…} / \times (not already inside $…$).
_BARE_LATEX_INLINE = re.compile(
    r"(?<!\$)"
    r"("
    r"\\(?:frac|dfrac|tfrac)\{[^{}]+\}\{[^{}]+\}"
    r"|\\sqrt\{[^{}]+\}"
    r"|\\(?:times|cdot|div|pm|mp|leq|geq|neq)"
    r")"
    r"(?!\$)",
)

# Bare \left ... \right groups (often emitted without $...$).
_LEFT_RIGHT_INLINE = re.compile(
    r"(?<!\$)"
    r"("
    r"\\left(?:\\\(|\\\)|\\\[|\\\]|\\\{|\\\}|\\\||[()\[\]{}|.])"
    r"[\s\S]*?"
    r"\\right(?:\\\(|\\\)|\\\[|\\\]|\\\{|\\\}|\\\||[()\[\]{}|.])"
    r")"
    r"(?!\$)",
)


def repair_json_latex_escapes(text: str) -> str:
    """Restore LaTeX commands broken by JSON \\f, \\t, \\n escapes in LLM output."""
    if not text:
        return text
    out = text
    for broken, fixed in _JSON_LATEX_REPAIRS:
        out = out.replace(broken, fixed)
    return out


def wrap_bare_latex_expressions(text: str) -> str:
    """Wrap un-delimited \\frac{…}{…} and similar in $…$ for KaTeX."""
    out = _LEFT_RIGHT_INLINE.sub(lambda m: f"${m.group(1)}$", text)
    return _map_outside_math_delimiters(
        out,
        lambda segment: _BARE_LATEX_INLINE.sub(lambda m: f"${m.group(1)}$", segment),
    )


_BLOCK_MATH_RE = re.compile(r"\$\$([\s\S]+?)\$\$")
_INLINE_MATH_RE = re.compile(r"(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)")


def _map_outside_math_delimiters(
    text: str, transform: Callable[[str], str]
) -> str:
    """Apply *transform* only outside existing $…$ / $$…$$ (OCR often wraps whole equations)."""
    if "$" not in text:
        return transform(text)

    out: list[str] = []
    pos = 0
    for block in _BLOCK_MATH_RE.finditer(text):
        out.append(transform(text[pos : block.start()]))
        out.append(block.group(0))
        pos = block.end()

    tail = text[pos:]
    inline_pos = 0
    for inline in _INLINE_MATH_RE.finditer(tail):
        out.append(transform(tail[inline_pos : inline.start()]))
        out.append(inline.group(0))
        inline_pos = inline.end()
    out.append(transform(tail[inline_pos:]))
    return "".join(out)


_SPACE_BEFORE_INLINE_MATH = re.compile(r"([:;,])(\$)")

# LLM answers often omit $…$ around «x = \pm 5».
_VARIABLE_PM_ANSWER_RE = re.compile(
    r"(?<!\$)"
    r"([a-zA-Z](?:_\{?[^{}]+\}?)?\s*=\s*\\pm\s*-?\d+(?:\.\d+)?)"
    r"(?!\$)",
)


def ensure_space_before_inline_math(text: str) -> str:
    """Insert a space after : ; , when LaTeX starts immediately (GigaChat omits it)."""
    return _SPACE_BEFORE_INLINE_MATH.sub(r"\1 \2", text)


def normalize_answer_math(text: str) -> str:
    """Wrap bare LaTeX in variant answers (e.g. x = \\pm 5) for KaTeX."""
    if not text.strip():
        return text
    out = repair_json_latex_escapes(text.strip())
    out = _VARIABLE_PM_ANSWER_RE.sub(_wrap_inline, out)
    if "$" not in out:
        out = wrap_bare_latex_expressions(out)
    if "\\" in out and "$" not in out:
        return f"${out}$"
    return out


_FRAC_IN_DOLLARS = re.compile(
    r"\$\s*\\(?:dfrac|tfrac|frac)\{([^{}]+)\}\{([^{}]+)\}\s*\$"
)
_FRAC_BARE = re.compile(r"\\(?:dfrac|tfrac|frac)\{([^{}]+)\}\{([^{}]+)\}")

_VULGAR_FRACTIONS: tuple[tuple[str, str], ...] = (
    ("1/2", "½"),
    ("1/3", "⅓"),
    ("2/3", "⅔"),
    ("1/4", "¼"),
    ("3/4", "¾"),
    ("1/5", "⅕"),
    ("2/5", "⅖"),
    ("3/5", "⅗"),
    ("4/5", "⅘"),
    ("1/6", "⅙"),
    ("5/6", "⅚"),
    ("1/8", "⅛"),
    ("3/8", "⅜"),
    ("5/8", "⅝"),
    ("7/8", "⅞"),
)

_SUPERSCRIPT_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
_SUBSCRIPT_DIGITS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _to_stacked_fraction(match: re.Match[str]) -> str:
    numerator = match.group(1)
    denominator = match.group(2)
    return (
        f"{numerator.translate(_SUPERSCRIPT_DIGITS)}⁄"
        f"{denominator.translate(_SUBSCRIPT_DIGITS)}"
    )


def simplify_fractions_for_print(text: str) -> str:
    """Use slash fractions for PDF — WeasyPrint often breaks KaTeX \\frac layout."""
    if not text:
        return text
    out = repair_json_latex_escapes(text)
    out = _FRAC_IN_DOLLARS.sub(r"\1/\2", out)
    out = _FRAC_BARE.sub(r"\1/\2", out)
    # Strip common LaTeX wrapper commands in print-friendly mode.
    out = out.replace(r"\left(", "(").replace(r"\right)", ")")
    out = out.replace(r"\left[", "[").replace(r"\right]", "]")
    out = out.replace(r"\left\{", "{").replace(r"\right\}", "}")
    out = out.replace(r"\left|", "|").replace(r"\right|", "|")
    out = out.replace(r"\cdot", "·").replace(r"\times", "·")
    # Keep mixed fractions readable in print (same visual style as DOCX export).
    for frac, glyph in _VULGAR_FRACTIONS:
        out = re.sub(rf"\b(\d+)\s+{re.escape(frac)}\b", rf"\1{glyph}", out)
    # Render generic fractions in a more fraction-like text form.
    out = re.sub(r"\b(\d{1,3})/(\d{1,3})\b", _to_stacked_fraction, out)
    return out


def _normalize_math_outside_delimiters(segment: str) -> str:
    out = _POLY_EQ_RE.sub(_wrap_inline, segment)
    out = _DISCRIMINANT_RE.sub(_wrap_inline, out)
    return wrap_bare_latex_expressions(out)


def normalize_caret_math_delimiters(text: str) -> str:
    """Turn bare x^2 … = 0 into $...$ so UI/PDF KaTeX can render."""
    if not text.strip():
        return text
    out = repair_json_latex_escapes(text)
    out = _map_outside_math_delimiters(out, _normalize_math_outside_delimiters)
    return ensure_space_before_inline_math(out)


def reference_uses_latex_delimiters(text: str) -> bool:
    """True when эталон already uses $ or $$ math markers."""
    return bool(re.search(r"\$\$[\s\S]+?\$\$|\$[^$\n]+\$", text))
