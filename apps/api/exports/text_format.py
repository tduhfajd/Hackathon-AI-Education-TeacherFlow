"""Convert plain-text worksheets to simple HTML for export and display parity."""

from __future__ import annotations

import html
import re

from apps.api.exports.math_delimiters import normalize_caret_math_delimiters

_NUMBERED = re.compile(r"^(\d+)([\.\)])\s+(.+)$")
_SECTION = re.compile(
    r"^(?:"
    r"часть\s+[a-zа-я0-9]+"
    r"|part\s+[a-z0-9]+"
    r"|exercise\s+[a-z0-9]+"
    r"|задание\s+\d+"
    r"|[A-ZА-Я]\.\s"
    r")",
    re.IGNORECASE,
)
# Lowercase а)/б)/a)/b) sub-items and em-dash lines continue the previous task.
_SUB_ITEM = re.compile(r"^(?:[а-яa-z][\.\)]\s|—\s)")


def normalize_worksheet_line_breaks(text: str) -> str:
    """Turn LLM literal ``\\n2)`` sequences into real line breaks before parsing."""
    if not text:
        return text
    out = text.replace("\r\n", "\n")
    out = out.replace("\\r\\n", "\n").replace("\\n", "\n")
    # Some generator outputs leak LaTeX line-break style ``\\2)`` between tasks.
    # Treat it as a task separator, but keep regular LaTeX commands untouched.
    out = re.sub(r"\\\\(?=\s*\d+[\.\)]\s)", "\n", out)
    out = out.replace("\\\n", "\n")
    return out


def _next_nonempty_line(lines: list[str], start: int) -> str | None:
    for raw in lines[start + 1 :]:
        stripped = raw.strip()
        if stripped:
            return stripped
    return None


def format_plain_text_to_html(
    text: str,
    *,
    print_friendly_math: bool = False,
    render_task_list: bool = True,
) -> str:
    """Turn school worksheet plain text into paragraphs and ordered lists."""
    normalized = normalize_worksheet_line_breaks(text).strip()
    if print_friendly_math:
        from apps.api.exports.math_delimiters import simplify_fractions_for_print

        normalized = simplify_fractions_for_print(normalized)
    else:
        normalized = normalize_caret_math_delimiters(normalized)
    if not normalized:
        return "<p></p>"

    lines = normalized.split("\n")
    parts: list[str] = []
    paragraph: list[str] = []
    in_list = False
    li_open = False
    li_num = 0
    li_delim = "."
    li_lines: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if not paragraph:
            return
        body = html.escape("\n".join(paragraph))
        parts.append(f"<p>{body.replace(chr(10), '<br/>')}</p>")
        paragraph = []

    def close_current_li() -> None:
        nonlocal li_open, li_lines, li_num, li_delim
        if not li_open:
            return
        body = "<br/>".join(html.escape(ln) for ln in li_lines)
        if render_task_list:
            parts.append(f"<li><strong>{li_num}{li_delim}</strong> {body}</li>")
        else:
            parts.append(f"<p><strong>{li_num}{li_delim}</strong> {body}</p>")
        li_lines = []
        li_open = False

    def close_list() -> None:
        nonlocal in_list
        close_current_li()
        if in_list:
            if render_task_list:
                parts.append("</ol>")
            in_list = False

    for line_idx, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped:
            if in_list and li_open:
                nxt = _next_nonempty_line(lines, line_idx)
                if nxt and _SUB_ITEM.match(nxt):
                    continue
                close_current_li()
                continue
            flush_paragraph()
            close_list()
            continue

        numbered = _NUMBERED.match(stripped)
        if numbered:
            flush_paragraph()
            if not in_list:
                if render_task_list:
                    parts.append('<ol class="task-items">')
                in_list = True
            else:
                close_current_li()
            li_num = int(numbered.group(1))
            li_delim = numbered.group(2)
            li_lines = [numbered.group(3)]
            li_open = True
            continue

        if _SECTION.match(stripped):
            flush_paragraph()
            close_list()
            heading_class = (
                "section-heading"
                if re.match(
                    r"^(?:часть|part|exercise|задание)",
                    stripped,
                    re.IGNORECASE,
                )
                else ""
            )
            cls = f' class="{heading_class}"' if heading_class else ""
            parts.append(
                f"<p{cls}><strong>{html.escape(stripped)}</strong></p>"
            )
            continue

        if in_list and li_open:
            li_lines.append(stripped)
            continue

        close_list()
        paragraph.append(stripped)

    flush_paragraph()
    close_list()

    return "\n".join(parts) if parts else f"<p>{html.escape(normalized)}</p>"
