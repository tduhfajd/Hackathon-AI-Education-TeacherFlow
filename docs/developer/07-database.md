# 7. База данных

## 7.1 Технология

- **PostgreSQL 16** в production и dev compose.
- Драйвер hot path: **asyncpg** (`postgresql+asyncpg://...`).
- Миграции: **Alembic** sync URL (`postgresql://...` → `ALEMBIC_DATABASE_URL`).
- Тесты: часть integration использует **aiosqlite** с JSON-вариантами типов (см. комментарии в `models.py`).

## 7.2 Основные таблицы

| Модель | Таблица | Назначение |
|--------|---------|------------|
| `User` | `users` | Учитель (email, password_hash) |
| `SchoolClass` | `classes` | Класс |
| `ClassMember` | `class_members` | Ученики в классе |
| `Task` | `tasks` | Эталонное задание |
| `VariantSet` | `variant_sets` | Запуск генерации |
| `Variant` | `variants` | Один вариант (idx, content, answer, judges JSON) |
| `GenerationJob` | `generation_jobs` | Async job (status, step, errors, timing) |
| `VariantSetAssignment` | `variant_set_assignments` | Назначение set классу |
| `AssignmentRow` | `assignment_rows` | Строка на ученика (псевдоним) |
| `ShareLink` | `share_links` | Публичный slug |
| `ModificationEvent` | `modification_events` | Аудит правок / rollback |
| `MethodicalMaterial` | `methodical_materials` | Методички, КТП, критерии (blob + метаданные) |

Источник: `apps/api/db/models.py`.

## 7.3 Важные JSONB-поля

| Таблица | Поле | Содержание |
|---------|------|------------|
| `tasks` | `analyzed_json` | Кэш профиля analyzer |
| `tasks` | `methodical_advice_json` | Советник по эталону (`POST /tasks/{id}/methodical-check`) |
| `tasks` | `tags` | ARRAY(TEXT) — библиотека / pin |
| `variant_sets` | `params_json` | Параметры генерации (N, quality_mode, …) |
| `variant_sets` | `prompt_versions_json` | Версии промптов прогона |
| `variant_sets` | `analyzed_profile_json` | Снимок профиля на момент set |
| `variant_sets` | `methodical_advice_json` | Советник по комплекту (`POST /variant_sets/{id}/methodical-check`) |
| `variants` | `judge_results_json` | Вердикты судей |
| `generation_jobs` | метаданные ошибок | `error_code`, `error_detail` |

Postgres-специфика: `ARRAY`, `JSONB`. На SQLite в тестах — fallback на `JSON`.

## 7.4 Статусы (CHECK constraints)

**`variant_sets.status`:** `pending`, `ok`, `partial`, `failed`.

**`generation_jobs.status`:** `queued`, `running`, `ok`, `failed`, `cancelled`.

**`tasks.source_type`:** `text`, `pdf`, `docx`, `pptx`, `img`.

Константы в `models.py` — единый источник для кода и миграций.

## 7.5 Идемпотентность

`variant_sets.idempotency_key` — hash от `(task_id, params_json, user_id)`.  
Повторный `POST` с тем же ключом должен возвращать существующий set/job, а не запускать второй пайплайн (см. `routes/variants.py`, `idempotency.py`).

## 7.6 Миграции (Alembic)

Конфиг: `alembic.ini` → `script_location = apps/api/db/migrations`.

Env: `apps/api/db/migrations/env.py` читает `get_settings().alembic_database_url`.

Типичный workflow:

```bash
alembic upgrade head
# новая ревизия:
alembic revision -m "describe_change"
# отредактировать versions/*.py
alembic upgrade head
```

`make seed` = `alembic upgrade head` + `python -m apps.api.seed.policies`.

### Известные ревизии (ориентир)

| Revision file | Тема |
|---------------|------|
| `88d7744660d7_initial_schema.py` | Базовая схема |
| `a1b2c3d4e5f6_add_analyzed_profile_json.py` | Профиль на tasks |
| `b7e8f9a0c1d2_add_rich_text_html_columns.py` | HTML колонки |
| `b8c9d0e1f2a3_task_subject_catalog_fields.py` | Поля каталога предметов |
| `c3d4e5f6a7b8_add_llm_calls_skipped.py` | Метрики LLM |
| `a7b8c9d0e1f2_assignments.py` | Назначения |
| `e5f6a7b8c9d0_share_variant_card.py` | Share cards |
| `f6a7b8c9d0e1_classes.py` | Классы |
| `c9d0e1f2a3b4_variant_deleted_event.py` | События удаления |
| `d4e5f6a7b8c9_pptx_source_and_modification_events.py` | PPTX + modification_events |

Актуальный список: `ls apps/api/db/migrations/versions/`.

## 7.7 Сессии в коде

- Request handlers: dependency inject async session, commit/rollback в middleware или явно.
- `job_runner`: **отдельная** сессия в worker — не reuse request scope.

## 7.8 Бэкапы и данные

- Медиа-файлы — **не в БД**, каталог `MEDIA_ROOT` (volume в prod).
- Бэкап Postgres — вне scope приложения; на pet-server — политика хостинга.

## 7.9 Изменение схемы (чеклист)

1. Правка `db/models.py`.
2. `alembic revision` + upgrade.
3. Обновить Pydantic-схемы API и типы в `api-client.ts` при изменении контракта.
4. Integration-тест.
5. Если затрагивает профиль/варианты — оценить влияние на goldset.
