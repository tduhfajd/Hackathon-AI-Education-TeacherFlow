#!/usr/bin/env python3
"""Build static PDF of the teacher help center for offline / print use.

Output: apps/web/public/help/teacherflow-help.pdf
Run: make help-pdf  (or python scripts/build_help_pdf.py)

Prose is sourced from scripts/help_pdf_bodies.py — keep in sync with
apps/web/content/help/*-article.tsx when articles change. See docs/help-center.md.
"""

from __future__ import annotations

import html
import re
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = REPO_ROOT / "apps/web/lib/help/catalog.ts"
OUTPUT_PATH = REPO_ROOT / "apps/web/public/help/teacherflow-help.pdf"

INTRO_HTML = """
<p class="lead"><strong>Дорогой Учитель,</strong></p>
<p>Мы понимаем твою боль — подготовка нескольких вариантов одного задания
отнимает время, которое хочется потратить на учеников, а не на копирование
условий в Word. <strong>TeacherFlow</strong> помогает: ты загружаешь эталон —
сервис предлагает варианты той же сложности, а ты решаешь, что оставить,
подправить и раздать классу.</p>
<p>Эта справка написана простым языком. Здесь нет «для программистов» — только
то, что видишь на экране. Вопросы — Telegram @vadim_evgrafov.</p>
"""

STYLES = """
@page {
  size: A4;
  margin: 2cm 2.2cm 2.2cm 2.2cm;
  @bottom-center {
    content: counter(page);
    font-size: 9pt;
    color: #64748b;
  }
}
body {
  font-family: "DejaVu Sans", sans-serif;
  font-size: 11.5pt;
  line-height: 1.45;
  color: #0f172a;
}
h1 { font-size: 20pt; color: #1e3a5f; margin: 0 0 0.4em; }
h2.article-title {
  font-size: 16pt;
  color: #1e3a5f;
  margin: 0 0 0.35em;
  page-break-before: always;
}
h2.article-title:first-of-type { page-break-before: avoid; }
h3 { font-size: 12.5pt; margin: 1.1em 0 0.35em; color: #1e293b; }
p { margin: 0.35em 0; }
.lead { font-size: 12.5pt; }
.meta { font-size: 9.5pt; color: #64748b; margin-top: 2em; }
.toc { page-break-after: always; }
.toc h2 { font-size: 14pt; margin-bottom: 0.6em; }
.toc p { margin: 0.25em 0; }
.toc a {
  color: #0f172a;
  text-decoration: none;
}
.toc a::after {
  content: leader(".") target-counter(attr(href), page);
}
.ui-note {
  background: #f1f5f9;
  border-left: 3px solid #94a3b8;
  padding: 0.5em 0.75em;
  font-size: 10.5pt;
  margin: 0.6em 0;
}
ul, ol { margin: 0.35em 0 0.35em 1.2em; padding: 0; }
li { margin: 0.2em 0; }
dl { margin: 0.5em 0; }
dt { font-weight: bold; margin-top: 0.6em; }
dd { margin: 0.15em 0 0 0; color: #334155; }
.cover { page-break-after: always; }
"""


def _parse_catalog() -> list[tuple[int, str, str, str]]:
    text = CATALOG_PATH.read_text(encoding="utf-8")
    blocks = re.findall(
        r"slug:\s*\"([^\"]+)\".*?title:\s*\"([^\"]+)\".*?description:\s*\"([^\"]+)\".*?order:\s*(\d+)",
        text,
        flags=re.DOTALL,
    )
    if not blocks:
        raise RuntimeError(f"Could not parse articles from {CATALOG_PATH}")
    rows = [(int(order), slug, title, desc) for slug, title, desc, order in blocks]
    rows.sort(key=lambda r: r[0])
    return rows


def _build_html(articles: list[tuple[int, str, str, str]], bodies: dict[str, str]) -> str:
    built = date.today().isoformat()
    toc_items = "\n".join(
        f'<p><a href="#{html.escape(slug)}">{html.escape(title)}</a></p>'
        for _order, slug, title, _desc in articles
    )
    sections: list[str] = []
    for _order, slug, title, desc in articles:
        body = bodies.get(slug)
        if body is None:
            print(f"warning: no PDF body for slug {slug!r}", file=sys.stderr)
            body = f"<p>{html.escape(desc)}</p>"
        sections.append(
            f'<section id="{html.escape(slug)}">'
            f'<h2 class="article-title">{html.escape(title)}</h2>'
            f'<p class="meta">{html.escape(desc)}</p>'
            f"{body}"
            f"</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8"/>
<title>Справка TeacherFlow</title>
<style>{STYLES}</style>
</head>
<body>
<div class="cover">
  <h1>Справка TeacherFlow</h1>
  <p class="meta">Сборка от {html.escape(built)} · teacherflow.ru/help</p>
  {INTRO_HTML}
</div>
<nav class="toc">
  <h2>Оглавление</h2>
  {toc_items}
</nav>
{"".join(sections)}
<p class="meta">Поддержка: Telegram @vadim_evgrafov · teacherflow.ru</p>
</body>
</html>"""


def main() -> int:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    from help_pdf_bodies import BODIES  # noqa: PLC0415

    try:
        from weasyprint import HTML
    except ImportError as exc:
        print("weasyprint is required: pip install -e '.[dev]'", file=sys.stderr)
        raise SystemExit(1) from exc

    articles = _parse_catalog()
    missing = [slug for _, slug, _, _ in articles if slug not in BODIES]
    if missing:
        print(f"error: missing PDF bodies for: {', '.join(missing)}", file=sys.stderr)
        return 1

    doc = _build_html(articles, BODIES)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=doc, base_url=str(REPO_ROOT)).write_pdf(OUTPUT_PATH)
    size_kb = OUTPUT_PATH.stat().st_size // 1024
    print(f"Wrote {OUTPUT_PATH} ({size_kb} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
