# 4. Backend (FastAPI)

## 4.1 Точка входа

`apps/api/main.py` — фабрика `create_app()`:

- Lifespan: учёт `app.state.background_tasks` для graceful shutdown (~5 с ожидания in-flight генераций).
- Middleware (порядок): `RateLimitMiddleware` → `RequestIDMiddleware` → `CORSMiddleware`.
- Подключение роутеров (см. таблицу ниже).

Запуск: `uvicorn apps.api.main:app`.

## 4.2 Конфигурация

**Единственный источник typed-настроек:** `apps/api/config.py` (`Settings`, `get_settings()`).

Правило при добавлении env:

1. Поле в `Settings` + комментарий.
2. Строка в `.env.example`.
3. Потребитель импортирует `get_settings()`, не `os.environ`.

Группы полей: runtime, LLM, DB, JWT, публичные URL/CORS, rate limits, subject catalog rollout. Полный список — в [03-local-development.md](03-local-development.md) и `.env.example`.

## 4.3 HTTP API (обзор роутов)

| Модуль | Префикс / пути | Назначение |
|--------|----------------|------------|
| `routes/root.py` | `GET /` | HTML-лендинг API |
| `routes/config_public.py` | `GET /config/public` | Feature flags для UI |
| `routes/health.py` | `/healthz`, `/readyz` | Liveness / readiness (DB) |
| `routes/auth.py` | `/auth/signup`, `/login`, `/me` | JWT auth |
| `routes/tasks.py` | `/tasks` | CRUD эталона, analyze, upload, `POST .../methodical-check` |
| `routes/variants.py` | `/variant_sets` | Создание set, patch вариантов, refine, regenerate, `POST .../methodical-check` |
| `routes/methodical.py` | `/methodical_materials` | CRUD методматериалов, `resolve_check_materials` |
| `routes/jobs.py` | `/generation_jobs/{id}`, `.../stream` | Polling, SSE прогресса |
| `routes/exports.py` | `/exports/.../pdf\|docx\|zip` | Выгрузки |
| `routes/share.py` | `/share_links`, `/share/{slug}` | Публичные ссылки |
| `routes/classes.py` | `/classes` | Классы, roster, import |
| `routes/assignments.py` | assignments под variant set | Назначение ученикам |
| `routes/library.py` | `/library` | Закреплённые задачи |
| `routes/media.py` | `/media/upload`, `/media/{filename}` | Файлы на диске |
| `routes/subjects.py` | `/subjects/catalog` | Каталог предметов |
| `routes/stats.py` | `/stats/...` | Сводки для учителя |

OpenAPI: `/docs`, `/redoc` на API-хосте.

## 4.4 Аутентификация

| Файл | Роль |
|------|------|
| `auth/hashing.py` | bcrypt hash/verify |
| `auth/jwt.py` | create/decode access token |
| `auth/dependencies.py` | `get_current_user` для Depends |

Токен: Bearer JWT, payload `sub` = user id. Срок — `jwt_access_token_expire_minutes` (по умолчанию 7 дней).

## 4.5 Слой данных

| Файл | Роль |
|------|------|
| `db/models.py` | SQLAlchemy 2 models |
| `db/session.py` | async engine + session factory |
| `db/events.py` | ORM hooks при необходимости |
| `db/migrations/` | Alembic revisions |

Детали таблиц: [07-database.md](07-database.md).

## 4.6 Фоновые задачи генерации

`apps/api/pipeline/job_runner.py`:

- `spawn_generation_task()` — создаёт `asyncio.Task`, не `BackgroundTasks`.
- `asyncio.to_thread(run_pipeline, ...)`.
- Semaphore: `get_settings().llm_concurrency` (не фиксированные 8 — см. код).
- Timeout: `pipeline_wallclock_seconds` (default **300** с).
- Собственная DB-сессия в worker (request session уже закрыта).
- `request_id` захватывается строкой при spawn.

Статусы `variant_sets`: `pending` → `ok` | `partial` | `failed`.  
`generation_jobs`: `queued` → `running` → `ok` | `failed`.

## 4.7 Экспорт и медиа

| Пакет | Назначение |
|-------|------------|
| `exports/pdf.py`, `docx`, `zip_export` | Сборка файлов |
| `exports/templates/*.html` | Jinja-шаблоны |
| `exports/static/katex/` | Офлайн KaTeX для PDF |
| `media_store.py` | Загрузки в `MEDIA_ROOT` (`data/media`) |

`make katex-assets` синхронизирует шрифты KaTeX из npm-пакета.

## 4.8 Каталог предметов

`apps/api/subjects/`:

- `catalog.yaml` — предметы ФОП (класс, код, family).
- `loader.py`, `rollout.py` — что показывать в UI/API.
- `validation.py` — валидация task.subject_* полей.

Флаги: `SUBJECT_CATALOG_ENABLED`, `SUBJECTS_ALL_ENABLED`, `SUBJECTS_REPORT_ONLY_GOLDSET`.

## 4.9 Вспомогательные пакеты

| Пакет | Назначение |
|-------|------------|
| `ratelimit.py` | In-process лимиты |
| `middleware.py` | Request ID |
| `landing.py` | HTML для `GET /` |
| `observability/subject_metrics.py` | Агрегаты по предметам |
| `seed/policies.py` | Сид политик в БД (`make seed`) |
| `eval/goldset_matrix.py` | Матрица предметов для pytest |

## 4.10 Расширение API

1. Новый роутер в `routes/`, подключить в `main.py`.
2. Pydantic-схемы рядом с роутом или в `schemas` модуля.
3. Бизнес-логика генерации — только через `pipeline/`, не дублировать вызовы LLM.
4. Миграция Alembic при изменении схемы БД.
5. Integration-тест в `tests/integration/`; быстрый unit — с маркером `fast` где возможно.
