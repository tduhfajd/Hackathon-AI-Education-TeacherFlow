"""Strip worksheet headers from variant body text (name/date/title lines).

Teachers often upload a full self-study sheet; the generator may echo its
header into each variant. UI and PDF export add their own header — variant
`text` should contain only section labels and numbered tasks.
"""

from __future__ import annotations

import re

_NUMBERED = re.compile(r"^\d+[\.\)]\s+.+")
_SECTION = re.compile(
    r"^(?:часть\s+[a-zа-я0-9]+|part\s+[a-z0-9]+|exercise\s+[a-z0-9]+|задание\s+\d+)",
    re.IGNORECASE,
)

_BOILERPLATE = re.compile(
    r"^(?:"
    r"самостоятельн\w*"
    r"|контрольн\w*\s+работ"
    r"|self[\s-]*study"
    r"|worksheet"
    r"|математика\s*,?\s*\d"
    r"|english\s+language"
    r"|фамилия"
    r"|имя\s*:"
    r"|name\s*:"
    r"|класс\s*:"
    r"|class\s*:"
    r"|дата\s*:"
    r"|date\s*:"
    r"|вариант\s*[#№]?\s*\d"
    r"|variant\s*#?\s*\d"
    r"|время\s+выполнения"
    r"|калькулятор\s+не"
    r"|teacherflow"
    r")",
    re.IGNORECASE,
)

_INSTRUCTION = re.compile(
    r"^(?:"
    r"реши(те)?\s+"
    r"|ответьте\s+"
    r"|запишите\s+только"
    r"|в\s+ответах"
    r"|complete\s+the"
    r"|write\s+the"
    r"|answer\s+with"
    r")",
    re.IGNORECASE,
)


def _is_fill_in_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    if "___" in s or "…" in s:
        return True
    if re.search(r"_{4,}", s):
        return True
    return False


def _is_boilerplate_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return True
    if _NUMBERED.match(s) or _SECTION.match(s):
        return False
    if _BOILERPLATE.search(s):
        return True
    if _is_fill_in_line(s):
        return True
    if _INSTRUCTION.search(s):
        return True
    return False


def _numbered_markers_on_line(line: str) -> list[str]:
    """All ``N)`` / ``N.`` markers on a line (used to detect MC option rows)."""
    return re.findall(r"\d+[\.\)]", line.strip())


def count_numbered_task_items(text: str) -> int:
    """Count lines that start with a single numbered **task** marker.

    Lines with multiple ``1) … 2) …`` on one row are multiple-choice option rows,
    not separate worksheet tasks (see split-line MC in OBZH/safety fixtures).
    """
    normalized = strip_worksheet_boilerplate(text).replace("\r\n", "\n")
    if not normalized:
        return 0
    count = 0
    for line in normalized.split("\n"):
        stripped = line.strip()
        if not _NUMBERED.match(stripped):
            continue
        if len(_numbered_markers_on_line(stripped)) == 1:
            count += 1
    return count


def is_multi_item_worksheet(text: str) -> bool:
    """True when the reference has two or more numbered task lines (demo worksheets)."""
    return count_numbered_task_items(text) >= 2


def strip_worksheet_boilerplate(text: str) -> str:
    """Remove leading worksheet metadata; keep numbered tasks and section labels."""
    normalized = text.replace("\r\n", "\n").strip()
    if not normalized:
        return ""

    lines = normalized.split("\n")
    kept: list[str] = []
    started = False

    for line in lines:
        stripped = line.strip()
        if not started:
            if not stripped:
                continue
            if _NUMBERED.match(stripped) or _SECTION.match(stripped):
                started = True
                kept.append(line)
                continue
            if _is_boilerplate_line(stripped):
                continue
            started = True
            kept.append(line)
        else:
            if _is_boilerplate_line(stripped) and not _NUMBERED.match(stripped):
                if _BOILERPLATE.search(stripped) or _is_fill_in_line(stripped):
                    continue
            kept.append(line)

    result = "\n".join(kept).strip()
    return result if result else normalized


def variant_body_html(text: str, content_html: str | None = None) -> str:
    """Display/export HTML: strip worksheet headers, then format plain text."""
    from apps.api.exports.html_sanitize import html_to_plain_text, sanitize_html
    from apps.api.exports.text_format import format_plain_text_to_html

    plain = html_to_plain_text(content_html) if content_html else text
    stripped = strip_worksheet_boilerplate(plain)
    return sanitize_html(format_plain_text_to_html(stripped))
