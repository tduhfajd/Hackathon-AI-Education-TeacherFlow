# Smoke: Классы v1 + share по карточке

Короткая проверка цепочки **класс → назначение → PDF → share** без goldset и без live GigaChat.
Связанный план: [`plan-classes-v1.md`](plan-classes-v1.md).

---

## 1. Автоматически (локально, <10 с)

Из корня репозитория, с активированным venv:

```bash
make smoke-classes
```

Эквивалент:

```bash
RATE_LIMIT_ENABLED=false LLM_BACKEND=fake pytest -q \
  tests/integration/test_share.py \
  tests/integration/test_classes.py \
  tests/integration/test_assignments.py \
  tests/unit/test_assign_algorithm.py \
  tests/unit/test_assignment_export_payload.py \
  tests/unit/test_roster_import.py \
  tests/unit/test_share_routes.py \
  -m "not slow"
```

Ожидание: все тесты **passed** (один share pipeline-тест может быть `skipped` на SQLite — это норма).

Дополнительно перед PR:

```bash
make test-fast    # pre-commit, <5 с
make smoke        # API_URL=http://localhost:8000 — если стек поднят
```

---

## 2. Ручной сценарий для демо (~5 мин)

Предусловие: задание сгенерировано, `variant_set` в статусе ready (зелёные карточки).

| # | Шаг | Ожидание |
|---|-----|----------|
| 1 | `/classes` → «Новый класс» «5А» → вставить список ~20 ФИО (или DOCX) | Состав класса |
| 2 | (опц.) Добавить ещё учеников вторым импортом | Имена добавляются к составу |
| 3 | Открыть задание → **Раздать классу** | Модал: выбор класса |
| 4 | Отметить 17 «На уроке», 3 «Дистанция» → **Назначить** | Таблица: ученик \| вариант \| флаги |
| 5 | Проверить предупреждение V vs N (если учеников > вариантов) | Текст про повторы, числа V и N |
| 6 | **Скачать PDF (на уроке)** | PDF: 17 листов, на каждом имя + вариант, **без ответа** |
| 7 | **Скачать ключ** | PDF-таблица: ученик \| вариант \| ответ |
| 8 | У строки «Дистанция» → **Поделиться** | Ссылка в буфере |
| 9 | Открыть ссылку в инкогнито | Одна карточка, **нет** ответа, **нет** эталона, есть `student_label` |
| 10 | На карточке варианта (без assign) → «Ссылка для ученика» | Та же публичная страница одной карточки |
| 11 | Убедиться: нет кнопки «Поделиться» на весь комплект | Legacy share set убран из UI |

---

## 3. Прод (после деплоя)

```bash
make smoke-deploy
```

Затем шаги §2 на https://teacherflow.ru с демо-аккаунтом из README.

---

## 4. Что не проверяет этот smoke

- Качество генерации (goldset) — `make goldset`
- Полный LLM-пайплайн end-to-end — отдельный прогон задания
- DOCX/PDF экспорт **variant_set** (не assignment) — меню «Скачать» на странице задания
