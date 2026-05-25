# Тестовые артефакты для загрузки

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
