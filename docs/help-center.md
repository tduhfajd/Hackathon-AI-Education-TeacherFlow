# База знаний TeacherFlow — эксплуатация и правки

> Продуктовое ТЗ и план фаз: [`help-center-spec.md`](help-center-spec.md).  
> Публичный раздел: https://teacherflow.ru/help (без входа).

## Где что лежит

| Что | Путь |
|-----|------|
| Маршруты Next.js | `apps/web/app/help/` |
| Метаданные статей (nav, search) | `apps/web/lib/help/catalog.ts` |
| Текст статей (веб, живые демо) | `apps/web/content/help/*-article.tsx` |
| Демо-компоненты UI | `apps/web/components/help/demos/` |
| Реестр статей → компонент | `apps/web/lib/help/article-body.tsx` |
| PDF-текст (статичный HTML) | `scripts/help_pdf_bodies.py` |
| Сборка PDF | `scripts/build_help_pdf.py` → `apps/web/public/help/teacherflow-help.pdf` |
| Константы (Telegram, путь PDF) | `apps/web/lib/help/constants.ts` |

## Два источника текста (важно)

Веб-статьи и офлайн-PDF **не генерируются из одного файла**:

1. **Сайт** — React в `apps/web/content/help/*.tsx` (плюс `HelpUiDemo` с живыми компонентами продукта).
2. **PDF** — HTML-фрагменты в `scripts/help_pdf_bodies.py` (демо заменены короткой пометкой).

При любой правке формулировок в статье нужно **вручную синхронизировать** соответствующий блок в `help_pdf_bodies.py`.

Контроль: fast-тест проверяет, что у каждого slug из `catalog.ts` есть тело в `BODIES`:

```bash
pytest tests/unit/test_help_pdf.py -m fast
```

## Чеклист перед релизом справки

1. Правки в `apps/web/content/help/*-article.tsx` (и при новом slug — запись в `catalog.ts` + `article-body.tsx`).
2. Те же смысловые правки в `scripts/help_pdf_bodies.py` для этого slug.
3. `make help-pdf` (нужен WeasyPrint из `pip install -e ".[dev]"`).
4. Закоммитить обновлённый `apps/web/public/help/teacherflow-help.pdf`.
5. `pytest tests/unit/test_help_pdf.py -m fast` и `cd apps/web && npm run build` (статика `/help/*`).

После деплоя проверить:

- https://teacherflow.ru/help
- https://teacherflow.ru/help/teacherflow-help.pdf

## Новая статья (кратко)

1. Добавить запись в `apps/web/lib/help/catalog.ts` (`slug`, `title`, `description`, `keywords`, `order`).
2. Создать `apps/web/content/help/<slug>-article.tsx`.
3. Подключить в `apps/web/lib/help/article-body.tsx`.
4. Добавить HTML в `scripts/help_pdf_bodies.py` → `make help-pdf`.
5. При необходимости — демо в `apps/web/components/help/demos/`.

## Тон и язык

- Обращение на **«ты»**, без жаргона (LLM, pipeline, API, goldset).
- Точные подписи кнопок как в UI.
- Вступление на hub: `apps/web/components/help/help-intro.tsx` (должно совпадать по смыслу с титулом PDF в `build_help_pdf.py`, блок `INTRO_HTML`).

## Связанные команды

| Команда | Назначение |
|---------|------------|
| `make help-pdf` | Пересобрать PDF справки |
| `make test-fast` | В т.ч. `tests/unit/test_help_pdf.py` |
