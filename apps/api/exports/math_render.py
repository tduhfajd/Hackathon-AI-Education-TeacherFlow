"""Pre-render LaTeX in HTML for WeasyPrint PDF (KaTeX via Node when available)."""

from __future__ import annotations

import logging
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[3]
_KATEX_SCRIPT = _REPO_ROOT / "scripts" / "katex_html.mjs"
_KATEX_STATIC = Path(__file__).resolve().parent / "static" / "katex"


@lru_cache(maxsize=1)
def katex_static_dir() -> Path | None:
    """Directory with katex.min.css + fonts/ for WeasyPrint base_url."""
    if (_KATEX_STATIC / "katex.min.css").is_file():
        return _KATEX_STATIC
    return None


def _node_available() -> bool:
    return shutil.which("node") is not None


def render_math_in_html(html: str) -> str:
    """Replace TipTap math nodes and $...$ / $$...$$ with KaTeX HTML."""
    if not html or not html.strip():
        return html
    if not _node_available() or not _KATEX_SCRIPT.is_file():
        logger.warning("math_render: node or katex_html.mjs missing; leaving HTML unchanged")
        return html
    try:
        proc = subprocess.run(
            ["node", str(_KATEX_SCRIPT)],
            input=html.encode("utf-8"),
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.warning("math_render: subprocess failed: %s", exc)
        return html
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace")[:500]
        logger.warning("math_render: katex_html exit %s: %s", proc.returncode, err)
        return html
    return proc.stdout.decode("utf-8")


# Bleach extensions for KaTeX output (nested spans, MathML subset).
MATH_ALLOWED_TAGS = [
    "span",
    "div",
    "math",
    "semantics",
    "mrow",
    "mi",
    "mn",
    "mo",
    "msup",
    "msub",
    "mfrac",
    "msqrt",
    "mroot",
    "mtext",
    "annotation",
]

MATH_ALLOWED_ATTRS = {
    "span": ["class", "style", "data-latex", "data-type"],
    "div": ["class", "style"],
    "math": ["xmlns", "display"],
    "semantics": [],
    "mrow": [],
    "mi": ["mathvariant"],
    "mn": [],
    "mo": [],
    "msup": [],
    "msub": [],
    "mfrac": [],
    "msqrt": [],
    "mroot": [],
    "mtext": [],
    "annotation": ["encoding"],
}
