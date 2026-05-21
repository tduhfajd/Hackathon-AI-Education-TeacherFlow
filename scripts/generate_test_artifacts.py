#!/usr/bin/env python3
"""Generate upload test fixtures: txt, docx, pdf, png, jpeg.

Each worksheet contains 7–10 school-style tasks (realistic self-study / control work).

Output: docs/test-artifacts/{math,english}/*.{txt,docx,pdf,png,jpeg}

Run from repo root:
    python3 scripts/generate_test_artifacts.py
"""

from __future__ import annotations

import html
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT = REPO_ROOT / "docs" / "test-artifacts"

# (id, subject, title, header lines, numbered tasks)
SAMPLES: list[tuple[str, str, str, list[str], list[str]]] = [
    (
        "math_01_fractions",
        "math",
        "Самостоятельная работа № 3. Обыкновенные дроби",
        [
            "Математика, 5 класс",
            "Фамилия, имя: _________________________   Дата: __________",
            "Время выполнения: 25 минут. Калькулятор не использовать.",
            "",
            "Часть A. Найдите значение выражения (запишите только число).",
        ],
        [
            "1) Найдите 1/2 от числа 48.",
            "2) Найдите 3/4 от числа 60.",
            "3) Найдите 2/5 от числа 35.",
            "4) Найдите 5/6 от числа 54.",
            "",
            "Часть B. Сравните дроби, поставив знак <, > или =.",
            "",
            "5) Сравните 3/8 и 1/4.",
            "6) Сравните 5/12 и 7/18.",
            "",
            "Часть C. Текстовые задачи.",
            "",
            "7) В корзине 24 яблока. 1/3 яблок — зелёные. Сколько зелёных яблок?",
            "8) Торт разделили на 12 равных кусков. Съели 5 кусков. Какую часть торта съели? (Ответ — дробь в виде a/b.)",
            "9) Ученик прочитал 3/10 книги. В книге 120 страниц. Сколько страниц он прочитал?",
            "10) Мама испекла 20 пирожков. 1/4 с мясом, остальные с капустой. Сколько пирожков с капустой?",
        ],
    ),
    (
        "math_02_mixed_grade6",
        "math",
        "Самостоятельная работа № 5. Десятичные дроби и задачи",
        [
            "Математика, 6 класс",
            "Вариант 2",
            "Фамилия, имя: _________________________   Класс: _____",
            "",
            "Решите задачи. В ответах указывайте число или краткое решение, где нужно.",
        ],
        [
            "1) Сложите: 2,35 + 1,48.",
            "2) Вычислите: 5,6 − 2,75.",
            "3) Найдите произведение: 0,4 · 25.",
            "4) Разделите: 7,2 : 0,9.",
            "5) Из пункта А в пункт Б выехал велосипедист со скоростью 12 км/ч. Расстояние 36 км. Сколько часов он был в пути?",
            "6) Теплоход прошёл 180 км за 6 часов. Какова его средняя скорость?",
            "7) В магазине купили 3 кг яблок по 85 руб./кг и 2 кг груш по 110 руб./кг. Сколько рублей заплатили?",
            "8) Прямоугольник имеет длину 8 см и ширину 5 см. Найдите его периметр.",
            "9) Найдите площадь прямоугольника со сторонами 6 см и 4 см.",
            "10) Запишите 3/4 в виде десятичной дроби (если возможно — конечную).",
        ],
    ),
    (
        "english_01_present_simple",
        "english",
        "Self-study Worksheet: Present Simple",
        [
            "English language · Level A2 · Unit 4",
            "Name: _________________________   Class: _____   Date: __________",
            "",
            "A. Complete the sentences with the correct form of the verb in brackets.",
        ],
        [
            "1) She _____ (play) tennis every Sunday.",
            "2) They _____ (watch) TV in the evening.",
            "3) My brother _____ (study) English twice a week.",
            "4) The shop _____ (open) at 9 a.m.",
            "5) We _____ (not / like) cold weather.",
            "",
            "B. Make questions for the answers.",
            "",
            "6) _____ you _____ (live) in Moscow? — Yes, I do.",
            "7) _____ she _____ (speak) French? — No, she doesn't.",
            "",
            "C. Correct the mistake in each sentence (write the full correct sentence).",
            "",
            "8) He don't go to school on Saturdays.",
            "9) Do she works in a hospital?",
            "10) My parents plays golf on holidays.",
        ],
    ),
    (
        "english_02_past_simple",
        "english",
        "Self-study Worksheet: Past Simple",
        [
            "English language · Level A2 · Unit 6",
            "Name: _________________________   Date: __________",
            "",
            "A. Write the Past Simple form of the verb in brackets.",
        ],
        [
            "1) Yesterday we _____ (visit) our grandparents.",
            "2) She _____ (finish) her homework at 7 p.m.",
            "3) They _____ (not / go) to the cinema last night.",
            "4) _____ you _____ (see) the new film? — Yes, I did.",
            "5) He _____ (buy) a new bike last month.",
            "",
            "B. Put the words in the correct order.",
            "",
            "6) did / you / what / eat / for breakfast / ?",
            "7) on holiday / we / in July / were",
            "",
            "C. Read and answer (one short sentence).",
            "",
            "8) Tom walked to school because the bus was late. Why did Tom walk?",
            "9) The weather was rainy, so the match was cancelled. What happened to the match?",
            "10) Last year Anna lived in Sochi. Where did Anna live last year?",
        ],
    ),
]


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
            "Self-study",
            "Самостоятельная",
        )
    )


def write_docx(path: Path, title: str, header: list[str], tasks: list[str]) -> None:
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    doc.add_heading(title, level=1)
    for line in _all_lines(header, tasks):
        if not line.strip():
            doc.add_paragraph("")
            continue
        p = doc.add_paragraph(line)
        if _is_section_header(line):
            p.runs[0].bold = True
    doc.add_paragraph("")
    note = doc.add_paragraph("TeacherFlow · тестовый лист для проверки загрузки (7–10 заданий)")
    note.runs[0].font.size = Pt(9)
    note.runs[0].italic = True
    doc.save(path)


def write_pdf(path: Path, title: str, header: list[str], tasks: list[str]) -> None:
    from weasyprint import HTML

    parts: list[str] = [f"<h1>{html.escape(title)}</h1>"]
    for line in _all_lines(header, tasks):
        if not line.strip():
            parts.append("<br/>")
        elif _is_section_header(line):
            parts.append(f"<p><strong>{html.escape(line)}</strong></p>")
        else:
            parts.append(f"<p>{html.escape(line)}</p>")
    parts.append('<p class="meta">TeacherFlow · тестовый PDF (самостоятельная работа)</p>')
    body = "\n".join(parts)
    html_doc = f"""<!DOCTYPE html>
<html lang="ru">
<head><meta charset="utf-8"/>
<style>
  @page {{ size: A4; margin: 1.5cm 2cm; }}
  body {{ font-family: "DejaVu Sans", sans-serif; font-size: 11.5pt; line-height: 1.45; }}
  h1 {{ font-size: 16pt; color: #1e3a5f; margin-bottom: 0.6em; }}
  p {{ margin: 0.25em 0; }}
  .meta {{ font-size: 9pt; color: #666; margin-top: 1.5em; }}
</style>
</head>
<body>
{body}
</body>
</html>"""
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


def write_image(path: Path, title: str, header: list[str], tasks: list[str], fmt: str) -> None:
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
        for part in textwrap.wrap(line, width=wrap_width) or [line]:
            lines_render.append((part, bold))

    total_h = margin + line_h_title + 20
    for text, bold in lines_render[1:]:
        if not text:
            total_h += 10
        else:
            total_h += line_h_header if bold else line_h_body
    total_h += margin + 40
    height = max(1600, min(total_h, 3200))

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
        "TeacherFlow · тестовый скан самостоятельной работы",
        fill=(120, 120, 120),
        font=font_small,
    )

    if fmt == "jpeg":
        img.save(path, format="JPEG", quality=92)
    else:
        img.save(path, format="PNG")


def write_readme() -> None:
    content = """# Тестовые артефакты для загрузки

Реалистичные **самостоятельные работы** (по **7–10 заданий** в каждом файле) для теста `POST /tasks/upload`, парсера PDF/DOCX и OCR.

## Комплекты

| ID | Предмет | Заданий | Эталон для генерации (пример) |
|----|---------|---------|-------------------------------|
| `math_01_fractions` | Мат. 5 кл., дроби | 10 | Задание 2: «Найдите 3/4 от числа 60» |
| `math_02_mixed_grade6` | Мат. 6 кл., смешанная | 10 | Задание 5: задача на движение 12 км/ч, 36 км |
| `english_01_present_simple` | English A2 | 10 | Задание 1: She (play) tennis… |
| `english_02_past_simple` | English A2 | 10 | Задание 1: Yesterday we (visit)… |

Форматы каждого комплекта: `.txt`, `.docx`, `.pdf`, `.png`, `.jpeg`.

## Использование в UI

1. Загрузите любой файл с дашборда.
2. Проверьте распознанный текст (особенно для фото).
3. Для генерации вариантов можно вставить **одно** задание из листа в поле текста или загрузить файл целиком — analyzer увидит весь лист.

## Проверка парсера

```bash
python3 -c "
from pathlib import Path
from apps.api.pipeline.parser import parse
root = Path('docs/test-artifacts')
for p in sorted(root.rglob('*.*')):
    if p.suffix not in {'.txt','.pdf','.docx','.png','.jpeg'}: continue
    mime = {
        '.txt':'text/plain', '.pdf':'application/pdf',
        '.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.png':'image/png', '.jpeg':'image/jpeg',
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
    # Remove old filename if renamed
    old = OUT / "math" / "math_02_word_problem.txt"
    if old.exists():
        for ext in (".txt", ".docx", ".pdf", ".png", ".jpeg"):
            p = OUT / "math" / f"math_02_word_problem{ext}"
            if p.exists():
                p.unlink()

    for sample_id, subject, title, header, tasks in SAMPLES:
        folder = OUT / subject
        folder.mkdir(parents=True, exist_ok=True)
        base = folder / sample_id
        n_tasks = sum(1 for t in tasks if t.strip() and t.strip()[0].isdigit())

        write_txt(base.with_suffix(".txt"), header, tasks)
        write_docx(base.with_suffix(".docx"), title, header, tasks)
        write_pdf(base.with_suffix(".pdf"), title, header, tasks)
        write_image(base.with_suffix(".png"), title, header, tasks, "png")
        write_image(base.with_suffix(".jpeg"), title, header, tasks, "jpeg")
        print(f"  {subject}/{sample_id}.*  (~{n_tasks} numbered tasks)")

    write_readme()
    print(f"\nDone → {OUT.relative_to(REPO_ROOT)}/")


if __name__ == "__main__":
    main()
