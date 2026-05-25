"""Wrap caret-style math (x^2 - 3x + 1 = 0) in $...$ for KaTeX render and PDF export."""

from __future__ import annotations

import re

# Quadratic / polynomial equations ending in = 0 (GigaChat often omits $ delimiters).
_POLY_EQ_RE = re.compile(
    r"(?<!\$)"
    r"("
    r"\d*\s*[xX]"
    r"(?:\s*\^\s*\{?\d+\}?|\^{?\d+})?"
    r"(?:\s*[-+−]\s*(?:\d+\s*[xX](?:\s*\^\s*\{?\d+\}?)?|\d+))*"
    r"\s*=\s*0"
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


def normalize_caret_math_delimiters(text: str) -> str:
    """Turn bare x^2 … = 0 into $...$ so UI/PDF KaTeX can render."""
    if not text.strip():
        return text
    out = _POLY_EQ_RE.sub(_wrap_inline, text)
    out = _DISCRIMINANT_RE.sub(_wrap_inline, out)
    return out


def reference_uses_latex_delimiters(text: str) -> bool:
    """True when эталон already uses $ or $$ math markers."""
    return bool(re.search(r"\$\$[\s\S]+?\$\$|\$[^$\n]+\$", text))
