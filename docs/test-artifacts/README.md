# Тестовые артефакты для загрузки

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
