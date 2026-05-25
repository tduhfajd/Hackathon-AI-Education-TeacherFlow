"""Convert plain-text worksheets to simple HTML for export and display parity."""

from __future__ import annotations

import html
import re

from apps.api.exports.math_delimiters import normalize_caret_math_delimiters

_NUMBERED = re.compile(r"^(\d+)[\.\)]\s+(.+)$")
_SECTION = re.compile(
    r"^(?:часть\s+[a-zа-я0-9]+|part\s+[a-z0-9]+|exercise\s+[a-z0-9]+|задание\s+\d+)",
    re.IGNORECASE,
)


def format_plain_text_to_html(text: str) -> str:
    """Turn school worksheet plain text into paragraphs and ordered lists."""
    normalized = normalize_caret_math_delimiters(text.replace("\r\n", "\n").strip())
    if not normalized:
        return "<p></p>"

    lines = normalized.split("\n")
    parts: list[str] = []
    paragraph: list[str] = []
    in_list = False

    def flush_paragraph() -> None:
        nonlocal paragraph
        if not paragraph:
            return
        body = html.escape("\n".join(paragraph))
        parts.append(f"<p>{body.replace(chr(10), '<br/>')}</p>")
        paragraph = []

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            parts.append("</ol>")
            in_list = False

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            flush_paragraph()
            close_list()
            continue

        numbered = _NUMBERED.match(stripped)
        if numbered:
            flush_paragraph()
            if not in_list:
                parts.append('<ol class="task-items">')
                in_list = True
            num = int(numbered.group(1))
            body = numbered.group(2)
            parts.append(
                f'<li value="{num}"><strong>{num})</strong> {html.escape(body)}</li>'
            )
            continue

        if _SECTION.match(stripped):
            flush_paragraph()
            close_list()
            parts.append(
                f'<p class="section-heading"><strong>{html.escape(stripped)}</strong></p>'
            )
            continue

        close_list()
        paragraph.append(stripped)

    flush_paragraph()
    close_list()

    return "\n".join(parts) if parts else f"<p>{html.escape(normalized)}</p>"
