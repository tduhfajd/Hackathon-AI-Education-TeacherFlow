"""Wrap plain ``a/b`` fractions in CSS-flex stack spans for WeasyPrint PDF.

WeasyPrint cannot reliably render KaTeX HTML (it relies on absolute positioning
that the engine does not implement). For visual parity with the in-app card we
restore stacked fractions ourselves using a small ``<span class="frac">`` /
``<span class="mixfrac">`` markup that WeasyPrint renders cleanly via the
``display: inline-block`` + ``border-bottom`` trick from the export stylesheet.

The transform is intentionally narrow:
- runs on the export HTML *after* ``simplify_fractions_for_print`` and the
  paragraph builder have produced plain ``a/b`` text;
- only touches text segments between HTML tags (so we never corrupt existing
  attributes or class names);
- limits operands to 1-3 digits to avoid catching dates like ``2024/2025`` or
  the share-link slug.
"""

from __future__ import annotations

import re

_TAG_SPLIT = re.compile(r"(<[^>]+>)")

# Mixed fractions: "1 1/3", "2 5/6" → keep the integer next to the stack.
# Trailing lookahead rejects digits and slashes (so 2024/2025 stays intact) and
# decimals like "1/2.5"; a trailing sentence ``.`` is still allowed.
_MIXED_FRACTION = re.compile(
    r"(?<![\d.,/])(\d{1,3})\s+(\d{1,3})/(\d{1,3})(?![\d/])(?!\.\d)"
)
# Simple fractions: "1/2", "12/11". Same trailing rules as above.
_SIMPLE_FRACTION = re.compile(
    r"(?<![\d.,/])(\d{1,3})/(\d{1,3})(?![\d/])(?!\.\d)"
)


def _stack(num: str, den: str) -> str:
    return (
        '<span class="frac">'
        f'<span class="frac-num">{num}</span>'
        f'<span class="frac-den">{den}</span>'
        '</span>'
    )


def _mixed(integer: str, num: str, den: str) -> str:
    return (
        '<span class="mixfrac">'
        f'<span class="mixfrac-int">{integer}</span>'
        f'{_stack(num, den)}'
        '</span>'
    )


def _wrap_segment(text: str) -> str:
    text = _MIXED_FRACTION.sub(
        lambda m: _mixed(m.group(1), m.group(2), m.group(3)),
        text,
    )
    text = _SIMPLE_FRACTION.sub(
        lambda m: _stack(m.group(1), m.group(2)),
        text,
    )
    return text


def wrap_fractions_for_pdf(html: str) -> str:
    """Wrap ``a/b`` and ``N a/b`` patterns in CSS-flex stacked fraction spans.

    Only the *text* parts of ``html`` are transformed; HTML tags pass through
    untouched. The function is idempotent on outputs that already contain
    ``<span class="frac">`` markers because the regex skips children of tags.
    """
    if not html:
        return html
    parts = _TAG_SPLIT.split(html)
    for i, part in enumerate(parts):
        if not part or part.startswith("<"):
            continue
        parts[i] = _wrap_segment(part)
    return "".join(parts)
