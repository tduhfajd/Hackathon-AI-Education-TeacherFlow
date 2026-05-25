# Тестовые артефакты для загрузки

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
