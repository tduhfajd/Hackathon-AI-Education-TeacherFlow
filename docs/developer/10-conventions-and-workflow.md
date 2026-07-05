# 10. Конвенции и workflow

## 10.1 Git и ветки

| Правило | Деталь |
|---------|--------|
| Защита `main` | Только через Merge Request |
| Имена веток | `feat/<topic>`, `fix/<topic>`, `chore/<topic>` |
| Коммиты | [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `chore:`, `docs:`, `test:`, `refactor:` |
| Scope | `feat(api):`, `feat(web):`, `chore(infra):` |
| Язык сообщений | **English** |

Пример: `feat(api): batch difficulty judge to cut LLM calls`.

## 10.2 Языки в репозитории

| Область | Язык |
|---------|------|
| Код, комментарии, коммиты | English |
| UI-строки (`apps/web`) | Русский |
| Методология, research, карточка прототипа | Русский (как есть) |
| Developer handbook (`docs/developer/`) | Русский |

## 10.3 Python

- **3.12+**
- Типы везде; Pydantic v2 для API и LLM schemas
- Линтер: **ruff** (`make lint`)
- Импорты пакета: `apps.api.*` (editable install `pip install -e ".[dev]"`)

## 10.4 TypeScript / Next

- Strict type-check в CI локально: `npm run type-check`
- Компоненты UI — переиспользование `components/ui/`
- Не добавлять лишние зависимости без причины

## 10.5 Нерушимые контракты

Сводка для code review:

1. **LLM** — только `apps.api.llm.LLMClient.call(...)`.
2. **Генерация** — `job_runner` + `generation_jobs`, не BackgroundTasks/Celery.
3. **Semaphore** — `llm_concurrency` на уровне job, не безлимитный fan-out.
4. **Retry budget** — 4 на `variant_set`, не per-variant × N.
5. **Idempotency** — не плодить duplicate pipelines; methodical-check **не** участвует в ключе.
6. **Request ID** — прокидывать в LLM и логи.
7. **Goldset** — не ослаблять gate без осознанного изменения методологии.
8. **Goldset/antipattern YAML** — human-curated; не править «чтобы прошло».
9. **Cassettes** — только через `regen_goldset.py`.
10. **Help** — web + PDF синхронно при изменении статей.
11. **Methodical checks** — advisory + fail-open; два контура (эталон / комплект) независимы от generation job.

## 10.6 Промпты и политики

### Промпт (`apps/api/prompts/*.md`)

При **смысловом** изменении:

- Bump `version` в frontmatter
- Обновить `last_updated`
- Прогнать `make eval-prompt` на затронутых fixtures
- `make goldset` перед MR

### Policy (`apps/api/policies/*.yaml`)

При изменении порогов/осей:

- Bump `policy_version`
- `make goldset`
- При смене методологии — `scripts/regen_goldset.py` + согласование с `docs/difficulty-methodology.md`

## 10.7 Что не трогать без согласования

| Артефакт | Причина |
|----------|---------|
| `.gitlab-ci.yml` | Self-hosted runner, согласовать с владельцем |
| `docs/goldset/*.yaml` | Истина методологии |
| `docs/antipatterns/*.yaml` | То же |
| `tests/cassettes/*.json` | Детерминизм CI |
| Prod `.env` | Секреты |

## 10.8 Pull Request

Шаблон: `.github/PULL_REQUEST_TEMPLATE.md` или `.gitlab/merge_request_templates/`.

Минимум в описании MR:

- Что изменилось и зачем
- Как проверял (`make test-fast`, `make goldset`, скрин UI)
- Риски для пайплайна / промптов

## 10.9 Расширение продукта (куда класть код)

| Задача | Куда |
|--------|------|
| Новый REST endpoint | `apps/api/routes/` + тест integration |
| Новый шаг пайплайна | `apps/api/pipeline/` + unit + goldset сцена |
| Новый предмет (family) | `policies/families/`, `subjects/catalog.yaml`, goldset dir |
| Новый экран | `apps/web/app/` + `api-client.ts` |
| Новый экспорт | `apps/api/exports/` |
| Документация для разработчиков | `docs/developer/` |

## 10.10 Локальные артефакты вне git

См. `.gitignore`:

- `CLAUDE.md` — контракт для AI-агентов (если есть у автора)
- `DESIGN.md` — дизайн-система UI
- `instructions-and-cases/` — план хакатона, ТЗ
- Большая часть `docs/*` кроме allowlist

При передаче репозитория сторонней команде: клон с GitLab даёт slim docs; полный контекст — запросить эти файлы у maintainer или расширить allowlist в `.gitignore`.

## 10.11 Полезные ссылки

| Ресурс | URL / путь |
|--------|------------|
| Репозиторий | https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow |
| Prod | https://teacherflow.ru |
| API docs | https://api.teacherflow.ru/docs |
| Методология | `docs/difficulty-methodology.md` |
| Индекс developer docs | `docs/developer/README.md` |
