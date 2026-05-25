#!/usr/bin/env python3
"""Generate upload test fixtures: txt, docx, pdf, png.

Each worksheet contains **2 school-style tasks** (demo / smoke uploads).
Math worksheets include LaTeX ($...$, $$...$$) rendered via KaTeX in PDF.

Output: docs/test-artifacts/{math,english}/*.{txt,docx,pdf,png}

Run from repo root:
    python3 scripts/generate_test_artifacts.py
"""

from __future__ import annotations

import html
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT = REPO_ROOT / "docs" / "test-artifacts"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# (id, subject, title, header lines, numbered tasks)
SAMPLES: list[tuple[str, str, str, list[str], list[str]]] = [
    (
        "math_01_katex_algebra",
        "math",
        "Самостоятельная работа. Квадратные уравнения (KaTeX)",
        [
            "Математика, 8 класс",
            "Фамилия, имя: _________________________   Дата: __________",
            "Время: 20 минут. Запишите полное решение там, где указано.",
            "",
            "В условиях использована математическая запись (LaTeX / KaTeX).",
        ],
        [
            "1) Решите уравнение $$x^2 - 7x + 12 = 0$$. Запишите оба корня.",
            "2) Для уравнения $$2x^2 - 3x + 1 = 0$$ вычислите дискриминант по формуле "
            "$$D = b^2 - 4ac$$ и укажите, сколько корней имеет уравнение.",
        ],
    ),
    (
        "math_02_katex_geometry",
        "math",
        "Рабочий лист. Геометрия: формулы (KaTeX)",
        [
            "Математика, 7–8 класс",
            "Вариант для демонстрации формул",
            "Фамилия, имя: _________________________   Класс: _____",
            "",
        ],
        [
            "1) Прямоугольный треугольник с катетами $a = 6$ см и $b = 8$ см. "
            "Найдите гипотенузу $c$ по теореме Пифагора "
            "$$c = \\sqrt{a^2 + b^2}$$ (округлите до десятых).",
            "2) Круг радиуса $r = 5$ см. Найдите площадь по формуле $$S = \\pi r^2$$. "
            "Возьмите $\\pi \\approx 3{,}14$.",
        ],
    ),
    (
        "english_01_reading_a2",
        "english",
        "Worksheet: Daily routine (A2)",
        [
            "English language · Level A2",
            "Name: _________________________   Class: _____   Date: __________",
            "",
            "Read the text and answer the questions in full sentences.",
            "",
            "Text: Every morning Anna wakes up at 7:00. She has breakfast and walks "
            "to school with her friend Tom. In the evening she does her homework and "
            "reads for twenty minutes before bed.",
        ],
        [
            "1) What time does Anna wake up? What does she do before she goes to school?",
            "2) Who does Anna walk to school with? How long does she read in the evening?",
        ],
    ),
    (
        "english_02_grammar_b1",
        "english",
        "Worksheet: First conditional (B1)",
        [
            "English language · Level B1",
            "Name: _________________________   Date: __________",
            "",
            "A. Grammar — two tasks.",
        ],
        [
            "1) Complete the sentences with the correct form of the verb in brackets. "
            "Use the first conditional.\n"
            "   If it _____ (rain) tomorrow, we _____ (stay) at home and "
            "_____ (watch) a film.",
            "2) Rewrite the second sentence so that it has the same meaning as the first. "
            "Use the word in capitals.\n"
            "   «I can't go to the party because I don't have a ticket.» "
            "WOULD — If I _____ a ticket, I _____ to the party.",
        ],
    ),
]

FORMATS = (".txt", ".docx", ".pdf", ".png")


def _all_lines(header: list[str], tasks: list[str]) -> list[str]:
    return header + tasks


def write_txt(path: Path, header: list[str], tasks: list[str]) -> None:
    path.write_text("\n".join(_all_lines(header, tasks)) + "\n", encoding="utf-8")


def _is_section_header(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if s.startswith(("Часть ", "Part ", "A.", "B.", "C.")):
        return True
    if s.endswith(":") and len(s) < 80:
        return True
    return s.startswith(
        (
            "Математика",
            "English",
            "Фамилия",
            "Name:",
            "Время",
            "Вариант",
            "Worksheet",
            "Read the",
            "Text:",
            "В условиях",
            "Рабочий",
            "Самостоятельная",
        )
    )


def _line_for_docx(line: str) -> str:
    """DOCX: keep LaTeX delimiters as plain text for upload/editor tests."""
    return line.replace("\\", "\\")


def write_docx(path: Path, title: str, header: list[str], tasks: list[str]) -> None:
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    doc.add_heading(title, level=1)
    for line in _all_lines(header, tasks):
        if not line.strip():
            doc.add_paragraph("")
            continue
        p = doc.add_paragraph(_line_for_docx(line))
        if _is_section_header(line):
            p.runs[0].bold = True
    doc.add_paragraph("")
    note = doc.add_paragraph(
        "TeacherFlow · тестовый лист (2 задания). "
        "В PDF математика отображается через KaTeX."
    )
    note.runs[0].font.size = Pt(9)
    note.runs[0].italic = True
    doc.save(path)


def _line_to_html(line: str) -> str:
    if not line.strip():
        return "<br/>"
    if _is_section_header(line):
        return f"<p><strong>{html.escape(line)}</strong></p>"
    if "$" in line:
        return f"<p>{line}</p>"
    return f"<p>{html.escape(line)}</p>"


def write_pdf(path: Path, title: str, header: list[str], tasks: list[str]) -> None:
    from weasyprint import HTML

    from apps.api.exports.math_render import katex_static_dir, render_math_in_html

    parts: list[str] = [f"<h1>{html.escape(title)}</h1>"]
    for line in _all_lines(header, tasks):
        parts.append(_line_to_html(line))
    parts.append('<p class="meta">TeacherFlow · тестовый PDF (KaTeX для математики)</p>')
    body = render_math_in_html("\n".join(parts))

    katex_dir = katex_static_dir()
    katex_link = (
        '<link rel="stylesheet" href="katex.min.css"/>' if katex_dir else ""
    )
    html_doc = f"""<!DOCTYPE html>
<html lang="ru">
<head><meta charset="utf-8"/>
{katex_link}
<style>
  @page {{ size: A4; margin: 1.5cm 2cm; }}
  body {{ font-family: "DejaVu Sans", sans-serif; font-size: 11.5pt; line-height: 1.45; }}
  h1 {{ font-size: 16pt; color: #1e3a5f; margin-bottom: 0.6em; }}
  p {{ margin: 0.35em 0; }}
  .meta {{ font-size: 9pt; color: #666; margin-top: 1.5em; }}
  .katex-display {{ margin: 0.5em 0; }}
</style>
</head>
<body>
{body}
</body>
</html>"""
    if katex_dir:
        HTML(string=html_doc, base_url=str(katex_dir) + "/").write_pdf(path)
    else:
        HTML(string=html_doc).write_pdf(path)


def _find_font() -> str | None:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
    ]
    for p in candidates:
        if Path(p).is_file():
            return p
    return None


def _plain_for_image(line: str) -> str:
    """Raster preview: readable text without relying on KaTeX rendering."""
    return (
        line.replace("$$", "")
        .replace("$", "")
        .replace("\\sqrt", "√")
        .replace("\\pi", "π")
        .replace("{,}", ",")
        .replace("\\approx", "≈")
        .replace("^2", "²")
        .replace("\\", "")
    )


def write_image(path: Path, title: str, header: list[str], tasks: list[str]) -> None:
    from PIL import Image, ImageDraw, ImageFont

    font_path = _find_font()
    width = 1400
    margin = 50
    wrap_width = 72
    title_size = 26
    header_size = 17
    body_size = 16
    line_h_title = 34
    line_h_header = 24
    line_h_body = 22

    if font_path:
        font_title = ImageFont.truetype(font_path, title_size)
        font_header = ImageFont.truetype(font_path, header_size)
        font_body = ImageFont.truetype(font_path, body_size)
        font_small = ImageFont.truetype(font_path, 13)
    else:
        font_title = font_header = font_body = font_small = ImageFont.load_default()

    lines_render: list[tuple[str, bool]] = [(title, True)]
    for line in _all_lines(header, tasks):
        if not line.strip():
            lines_render.append(("", False))
            continue
        bold = _is_section_header(line)
        plain = _plain_for_image(line)
        for part in textwrap.wrap(plain, width=wrap_width) or [plain]:
            lines_render.append((part, bold))

    total_h = margin + line_h_title + 20
    for text, bold in lines_render[1:]:
        if not text:
            total_h += 10
        else:
            total_h += line_h_header if bold else line_h_body
    total_h += margin + 40
    height = max(900, min(total_h, 2400))

    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = margin

    for idx, (text, bold) in enumerate(lines_render):
        if not text:
            y += 10
            continue
        font = font_title if idx == 0 else (font_header if bold else font_body)
        color = (30, 58, 95) if idx == 0 else (20, 20, 20)
        draw.text((margin, y), text, fill=color, font=font)
        y += line_h_title if idx == 0 else (line_h_header if bold else line_h_body)

    draw.text(
        (margin, height - 36),
        "TeacherFlow · тестовый скан (2 задания)",
        fill=(120, 120, 120),
        font=font_small,
    )

    img.save(path, format="PNG")


def _cleanup_folder(folder: Path, keep_stems: set[str]) -> None:
    if not folder.is_dir():
        return
    for p in folder.iterdir():
        if p.is_file() and p.stem not in keep_stems:
            p.unlink()
            print(f"  removed stale {p.relative_to(OUT)}")


def write_readme() -> None:
    content = """# Тестовые артефакты для загрузки

Комплект **демонстрационных листов**: в каждом файле **ровно 2 задания** — удобно как эталон для генерации вариантов и для проверки загрузки `POST /tasks/upload`.

## Комплекты

| ID | Предмет | Содержание | KaTeX / LaTeX |
|----|---------|------------|----------------|
| `math_01_katex_algebra` | Мат. 8 кл. | Квадратное уравнение + дискриминант | Да (`$$...$$`, `$...$`) |
| `math_02_katex_geometry` | Мат. 7–8 кл. | Пифагор + площадь круга | Да |
| `english_01_reading_a2` | English A2 | Текст + 2 вопроса по тексту | — |
| `english_02_grammar_b1` | English B1 | First conditional (2 задания) | — |

Форматы каждого комплекта: `.txt`, `.docx`, `.pdf`, `.png`.

- **PDF (математика):** формулы отрисованы через **KaTeX** (как в экспорте TeacherFlow).
- **TXT / DOCX:** LaTeX-разметка в тексте — для проверки загрузки и редактора.
- **PNG:** «скан» листа (формулы упрощены до Unicode для читаемости OCR).

## Использование в UI

1. Создайте задание → загрузите любой файл или вставьте текст из `.txt`.
2. Для математики с формулами лучше проверить **PDF** и повторно открыть эталон в редакторе (KaTeX).
3. Для генерации вариантов можно взять **одно** из двух заданий как эталон или весь лист целиком.

## Проверка парсера

```bash
python3 -c "
from pathlib import Path
from apps.api.pipeline.parser import parse
root = Path('docs/test-artifacts')
for p in sorted(root.rglob('*.*')):
    if p.suffix not in {'.txt','.pdf','.docx','.png'}: continue
    mime = {
        '.txt':'text/plain', '.pdf':'application/pdf',
        '.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.png':'image/png',
    }[p.suffix]
    d = parse(p.read_bytes(), mime)
    print(p.name, d.char_count, 'chars')
"
```

## Регенерация

```bash
python3 scripts/generate_test_artifacts.py
```
"""
    (OUT / "README.md").write_text(content, encoding="utf-8")


def main() -> None:
    keep_stems = {sample_id for sample_id, *_ in SAMPLES}
    for subj in ("math", "english"):
        _cleanup_folder(OUT / subj, keep_stems)

    for sample_id, subject, title, header, tasks in SAMPLES:
        folder = OUT / subject
        folder.mkdir(parents=True, exist_ok=True)
        base = folder / sample_id
        n_tasks = sum(1 for t in tasks if t.strip() and t.strip()[0].isdigit())

        write_txt(base.with_suffix(".txt"), header, tasks)
        write_docx(base.with_suffix(".docx"), title, header, tasks)
        write_pdf(base.with_suffix(".pdf"), title, header, tasks)
        write_image(base.with_suffix(".png"), title, header, tasks)
        print(f"  {subject}/{sample_id}  ({n_tasks} tasks) → {', '.join(FORMATS)}")

    write_readme()
    print(f"\nDone → {OUT.relative_to(REPO_ROOT)}/")


if __name__ == "__main__":
    main()
