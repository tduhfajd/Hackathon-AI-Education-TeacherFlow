"""Sanitize rich-text HTML from TipTap and derive plain text for LLM/export fallbacks."""

from __future__ import annotations

import re
from html import unescape

import bleach

from apps.api.exports.math_render import MATH_ALLOWED_ATTRS, MATH_ALLOWED_TAGS

_ALLOWED_TAGS = [
    "p",
    "br",
    "strong",
    "b",
    "em",
    "i",
    "u",
    "s",
    "del",
    "mark",
    "ol",
    "ul",
    "li",
    "h1",
    "h2",
    "h3",
    "blockquote",
    "a",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "img",
    *MATH_ALLOWED_TAGS,
]
_ALLOWED_ATTRS: dict[str, list[str]] = {
    "a": ["href", "title", "rel", "target"],
    "img": ["src", "alt", "title"],
    "th": ["colspan", "rowspan"],
    "td": ["colspan", "rowspan"],
}
for tag, attrs in MATH_ALLOWED_ATTRS.items():
    _ALLOWED_ATTRS.setdefault(tag, [])
    for a in attrs:
        if a not in _ALLOWED_ATTRS[tag]:
            _ALLOWED_ATTRS[tag].append(a)


def sanitize_html(html: str) -> str:
    """Strip scripts/styles and limit tags to school worksheet formatting."""
    cleaned = bleach.clean(
        html.strip(),
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRS,
        protocols=["http", "https"],
        strip=True,
    )
    return cleaned or "<p></p>"


_BLOCK_BREAK = re.compile(
    r"</(?:p|li|h[1-3]|blockquote|div|tr)>\s*",
    re.IGNORECASE,
)
_TIPTAP_MATH_RE = re.compile(
    r'<span\b[^>]*data-type=["\'](inline-math|block-math)["\'][^>]*>[\s\S]*?</span>',
    re.IGNORECASE,
)


def _tiptap_math_to_plain(match: re.Match[str]) -> str:
    """Keep LaTeX when deriving plain text from TipTap Mathematics nodes."""
    full = match.group(0)
    typ_m = re.search(
        r'data-type=["\'](inline-math|block-math)["\']', full, flags=re.IGNORECASE
    )
    latex_m = re.search(r'data-latex=["\']([^"\']*)["\']', full, flags=re.IGNORECASE)
    if not latex_m:
        return ""
    latex = unescape(latex_m.group(1)).strip()
    if not latex:
        return ""
    if typ_m and typ_m.group(1).lower() == "block-math":
        return f"\n$${latex}$$\n"
    return f"${latex}$"


def html_to_plain_text(html: str) -> str:
    """Best-effort plain text for LLM prompts and DOCX line export."""
    if not html.strip():
        return ""
    s = _TIPTAP_MATH_RE.sub(_tiptap_math_to_plain, html)
    s = re.sub(
        r'<img[^>]*alt=["\']([^"\']*)["\'][^>]*>',
        lambda m: f"\n[Изображение: {m.group(1)}]\n" if m.group(1).strip() else "\n[Изображение]\n",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"<img[^>]*>", "\n[Изображение]\n", s, flags=re.IGNORECASE)
    s = re.sub(r"</t[dh]>", "\t", s, flags=re.IGNORECASE)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.IGNORECASE)
    s = _BLOCK_BREAK.sub("\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = unescape(s)
    lines = [ln.strip() for ln in s.splitlines()]
    collapsed: list[str] = []
    for ln in lines:
        if not ln and collapsed and collapsed[-1] == "":
            continue
        collapsed.append(ln)
    return "\n".join(collapsed).strip()
