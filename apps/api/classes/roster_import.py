"""Parse class rosters from pasted text or Word (.docx)."""

from __future__ import annotations

import io
import re

_MAX_DISPLAY_NAME_LEN = 120
_SPLIT_RE = re.compile(r"[\n\r,;]+")


def parse_names_from_docx(data: bytes) -> list[str]:
    """Extract display names from a Word roster (one name per paragraph)."""
    if not data:
        raise ValueError("empty docx file")
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError

    try:
        document = Document(io.BytesIO(data))
    except PackageNotFoundError as exc:
        raise ValueError("invalid or corrupt docx file") from exc
    lines = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    if not lines:
        raise ValueError("no text in docx")
    return parse_display_names("\n".join(lines))


def parse_display_names(text: str) -> list[str]:
    """Split pasted text into display names (one per line or comma-separated)."""
    seen: set[str] = set()
    out: list[str] = []
    for raw in _SPLIT_RE.split(text):
        name = raw.strip()
        if not name or len(name) > _MAX_DISPLAY_NAME_LEN:
            continue
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out
