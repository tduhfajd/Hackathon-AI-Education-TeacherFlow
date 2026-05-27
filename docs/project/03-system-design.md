# System Design Document

## 1. Обзор системы

Назначение системы: обеспечить end-to-end workflow генерации, проверки, редактирования и выдачи вариантов школьных заданий.

Границы системы: web UI, FastAPI backend, PostgreSQL, файловое хранилище медиа, интеграция с GigaChat, экспортные генераторы PDF/DOCX/ZIP.

Краткая архитектурная идея: Next.js frontend обращается к FastAPI по REST API; генерация выполняется асинхронной job, состояние и результаты сохраняются в PostgreSQL; LLM-вызовы изолированы в едином dispatch layer; качество контролируется pipeline-компонентами.

## 2. Архитектурные принципы

1. Teacher-in-the-loop: AI предлагает, учитель утверждает и правит.
2. Наблюдаемая асинхронность: длинная генерация не блокирует HTTP-запрос.
3. Единая точка LLM-вызовов: fake, recorded и live backend должны иметь общий контракт.
4. Проверяемость качества: prompts/policies должны иметь goldset и antipattern gates.
5. Простая MVP-инфраструктура: PostgreSQL как основной persistence layer, без Redis/Celery до появления реальной потребности.

## 3. Компоненты системы

| Компонент | Назначение | Что owns | Что не owns | Зависимости |
|---|---|---|---|---|
| `apps/web` | Пользовательский интерфейс | Навигация, формы, rich text, polling/SSE client | Бизнес-валидацию backend | FastAPI |
| `apps/api/routes` | HTTP API | Контракты запросов/ответов, auth, resource access | LLM-логику | DB, services |
| `apps/api/pipeline` | Генерация и проверка | Analyzer, generator, gates, judges, voting, repair | HTTP transport | LLM layer, policies |
| `apps/api/llm` | Провайдер LLM | fake/recorded/gigachat dispatch, schemas, metrics | Product decisions | GigaChat |
| `apps/api/db` | Persistence | ORM models, sessions, migrations | UI state | PostgreSQL |
| `apps/api/exports` | Экспорт | PDF/DOCX/ZIP payload rendering | Генерацию вариантов | DB data |
| `apps/api/subjects` | Предметный каталог | ФОП-каталог, rollout, validation | Качество вариантов | YAML catalog |
| `apps/api/policies` | Методические политики | Thresholds and family policies | UI | YAML policies |
| `infra` | Runtime/deploy | Docker compose, nginx routing | Application behavior | Docker, nginx |

## 4. Взаимодействие компонентов

Основной поток:

1. UI отправляет `POST /variant_sets`.
2. API проверяет auth, rate limit, idempotency.
3. API создает `variant_sets` и `generation_jobs`.
4. API возвращает `202` с `variant_set_id` и `job_id`.
5. Worker task запускает pipeline в отдельном thread.
6. Pipeline анализирует эталон, генерирует варианты, проверяет, чинит при необходимости.
7. Worker сохраняет variants, profile, judge results, metrics и финальный status.
8. UI получает прогресс через SSE или polling и затем показывает результат.

Синхронные взаимодействия: CRUD задач, классов, редактирование вариантов, экспорт, получение share.

Асинхронные взаимодействия: generation job, regenerate job, progress stream.

Пограничные точки: GigaChat API, браузерные загрузки файлов, публичные share endpoints, media files.

## 5. Логика состояния и переходов

Основные статусы:

| Сущность | Статусы | Переходы |
|---|---|---|
| VariantSet | `pending`, `ok`, `partial`, `failed` | pending -> ok/partial/failed |
| GenerationJob | `queued`, `running`, `ok`, `failed`, `cancelled` | queued -> running -> ok/failed/cancelled |
| VotingDecision | `keep`, `warn`, `repair`, `needs_review` | repair может привести к keep/warn или needs_review |
| ShareLink | active/expired логически через `expires_at` | created -> expired |

Недопустимые переходы:

- `failed` job не должен silently отображаться как successful generation.
- `variant_card` share не может иметь `include_answers=true`.
- `variant_set` не может содержать два variants с одинаковым `idx`.
- `n_variants` вне диапазона 2-10 запрещен.

## 6. Модель данных на уровне дизайна

Ключевые сущности: User, Task, VariantSet, Variant, GenerationJob, ShareLink, SchoolClass, ClassMember, VariantSetAssignment, AssignmentRow, ModificationEvent.

Ownership данных:

- User owns tasks, classes, variant sets через tasks.
- VariantSet owns generated variants and generation jobs.
- ShareLink references VariantSet and optionally Variant.
- Assignment owns assignment rows.

Ограничения согласованности задаются ORM constraints, уникальными индексами и бизнес-валидацией routes/pipeline.

## 7. Интеграции

| Внешняя система | Тип | Назначение | Критичность | Поведение при сбое |
|---|---|---|---|---|
| GigaChat | HTTPS API | Analyzer, generator, OCR, judges, refine | Высокая | retries, job failed/partial, fake/recorded modes for tests |
| Browser | HTTP UI | Пользовательские действия | Высокая | UI error states |
| File system / volume | Local storage | User images/media, export temp | Средняя | upload/export error |
| PostgreSQL | DB | Источник истины | Критическая | readyz fail, API деградирует |

## 8. Нефункциональные архитектурные решения

Производительность: fast mode, batched judge prompts, cached analyzer profile, deterministic template path for number tasks.

Масштабируемость: MVP работает в одном worker; следующий шаг - shared queue/rate limit при горизонтальном росте.

Надежность: job table фиксирует progress, errors, attempts; shutdown drain ожидает in-flight tasks ограниченное время.

Безопасность: JWT auth, bcrypt passwords, CORS allowlist, public share without answers, rate limits.

Наблюдаемость: request id, job steps, LLM metrics, stats endpoints, smoke checks.

## 9. Архитектурные решения и trade-offs

| Решение | Причина | Альтернативы | Компромиссы |
|---|---|---|---|
| `asyncio.Task` + DB jobs вместо Celery | Быстрый MVP и меньше инфраструктуры | Celery/RQ/Redis | Требует одного worker или аккуратного масштабирования |
| JWT в localStorage | Простая клиентская auth для MVP | httpOnly cookies | Повышает требования к XSS hygiene |
| PostgreSQL как единственный shared state | Упрощает deployment | Redis + Postgres | In-process rate limit не shared |
| Pydantic schemas для LLM responses | Проверяемость JSON | Свободный текст | Нужна обработка validation errors |
| Fast/full quality modes | Баланс скорости и надежности | Всегда full | Учитель выбирает компромисс |

## 10. Риски и вопросы

- При росте трафика нужны shared queue, distributed rate limit и worker orchestration.
- Для формального production нужно уточнить персональные данные, срок хранения и privacy policy.
- Для расширения предметов нужен регулярный goldset и policy governance.
- Для более строгой безопасности желательно перенести auth в httpOnly cookies.

## 11. Трассировка

SDD покрывает FR-004-FR-018 и NFR performance/security/observability. Business rules BR-001-BR-007 отражены в data constraints, API validation и pipeline behavior.

