#!/usr/bin/env python3
"""Generate upload test fixtures: txt, docx, pdf, png.

Each worksheet contains **2 school-style tasks** (demo / smoke uploads).
Math uses `$...$` / `$$...$$` like a normal TeacherFlow worksheet (no meta labels).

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
        "Самостоятельная работа. Площадь, периметр и выражения",
        [
            "Математика · 5 класс",
            "Фамилия, имя: _________________________   Класс: _____   Дата: __________",
            "Время выполнения: 15 минут. Запишите ход решения.",
        ],
        [
            "1) Прямоугольник со сторонами $a = 12$ см и $b = 7$ см. "
            "Найдите периметр по формуле $$P = 2(a + b)$$ и площадь $$S = a \\cdot b$$ "
            "(укажите единицы измерения).",
            "2) Вычислите значение выражения при $x = 4$: "
            "$$\\dfrac{3x + 5}{2}$$. Запишите ответ числом.",
        ],
    ),
    (
        "math_02_katex_geometry",
        "math",
        "Самостоятельная работа. Дроби и простые уравнения",
        [
            "Математика · 6 класс",
            "Фамилия, имя: _________________________   Класс: _____   Дата: __________",
            "Время выполнения: 15 минут.",
        ],
        [
            "1) Найдите значение суммы $$\\dfrac{2}{5} + \\dfrac{1}{10}$$. "
            "Запишите ответ обычной дробью в несократимом виде.",
            "2) Решите уравнение $$3x - 7 = 14$$. Проверьте корень подстановкой в левую часть.",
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
            "Part A. Grammar",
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
            "Worksheet",
            "Read the",
            "Text:",
            "Самостоятельная",
            "Part ",
        )
    )


def write_docx(path: Path, title: str, header: list[str], tasks: list[str]) -> None:
    from docx import Document

    doc = Document()
    doc.add_heading(title, level=1)
    for line in _all_lines(header, tasks):
        if not line.strip():
            doc.add_paragraph("")
            continue
        p = doc.add_paragraph(line)
        if _is_section_header(line):
            p.runs[0].bold = True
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
    else:
        font_title = font_header = font_body = ImageFont.load_default()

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

Готовые **школьные листы** для проверки загрузки и генерации вариантов. В каждом файле **ровно 2 задания** с нумерацией `1)` / `2)`.

## Комплекты

| ID | Предмет | Содержание |
|----|---------|------------|
| `math_01_katex_algebra` | Математика, 5 кл. | Периметр, площадь прямоугольника + выражение с $x$ |
| `math_02_katex_geometry` | Математика, 6 кл. | Сложение дробей + линейное уравнение |
| `english_01_reading_a2` | English A2 | Текст + два вопроса |
| `english_02_grammar_b1` | English B1 | First conditional, два задания |

Форматы: `.txt`, `.docx`, `.pdf`, `.png`.

- **Математика:** в тексте формулы в `$...$` и `$$...$$` (как в обычном листе для TeacherFlow); в PDF они отрисованы для печати.
- **PNG:** упрощённый «скан» для проверки OCR (формулы как Unicode).

## Использование в UI

1. «Новое задание» → загрузите `.pdf` / `.docx` / `.png` или вставьте текст из `.txt`.
2. Для математики удобнее **PDF** или **TXT** — в эталоне должны остаться оба пункта `1)` и `2)`.
3. Генерация вариантов сохраняет число пронумерованных пунктов как в эталоне.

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
