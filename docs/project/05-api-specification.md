# API Specification

## 1. Область API

API обслуживает web frontend TeacherFlow и покрывает auth, задания, генерацию вариантов, jobs, экспорт, share, классы, назначения, медиа, каталог предметов, библиотеку и статистику.

Потребители API: Next.js web client, публичные share pages, smoke/integration tests.

Общие ограничения: JSON для основных контрактов, multipart для upload, file response для экспортов, JWT Bearer для приватных ресурсов.

## 2. Общие правила

- Формат данных: JSON UTF-8, Pydantic response models.
- Аутентификация: `Authorization: Bearer <jwt>`.
- Версионирование: MVP без URL-versioning; совместимость поддерживается через осторожные additive changes.
- Идемпотентность: `POST /variant_sets` вычисляет ключ по user/task/params.
- Rate limit: общий API per IP и generation per user.
- Ошибки: стандартный FastAPI JSON `{ "detail": ... }`, для jobs также `error_code` и `error_detail`.

## 3. Ресурсы

| Ресурс | Назначение |
|---|---|
| `/auth` | Регистрация, вход, текущий пользователь |
| `/tasks` | Эталонные задания |
| `/variant_sets` | Генерация и наборы вариантов |
| `/generation_jobs` | Статусы и поток событий генерации |
| `/exports` | PDF/DOCX/ZIP exports |
| `/share` | Публичные ссылки |
| `/classes` | Классы и ученики |
| `/assignments` | Назначение вариантов ученикам |
| `/subjects` | Каталог школьных предметов |
| `/library` | Библиотека заданий и pin |
| `/media` | Изображения rich text |
| `/stats` | Статистика продукта |

## 4. Операции

| Операция | Метод / путь | Назначение | Инициатор | Успешный результат |
|---|---|---|---|---|
| Signup | `POST /auth/signup` | Создать пользователя | Гость | JWT + user |
| Login | `POST /auth/login` | Войти | Гость | JWT + user |
| Me | `GET /auth/me` | Получить текущего пользователя | Пользователь | User |
| Create task | `POST /tasks` | Создать эталон | Пользователь | Task |
| Upload task | `POST /tasks/upload` | Создать task из файла | Пользователь | Task |
| Analyze task | `POST /tasks/{id}/analyze` | Получить профиль сложности | Пользователь | Analyzer profile |
| Create variant set | `POST /variant_sets` | Запустить генерацию | Пользователь | `202`, ids |
| Get variant set | `GET /variant_sets/{id}` | Получить результат | Пользователь | VariantSet |
| Latest variant set | `GET /variant_sets/by_task/{id}/latest` | Последний set по task | Пользователь | VariantSet/null |
| Regenerate variant | `POST /variant_sets/{set_id}/variants/{idx}/regenerate` | Перегенерировать idx | Пользователь | Job |
| Patch variant | `PATCH /variant_sets/{set_id}/variants/{idx}` | Ручная правка | Пользователь | Variant |
| Refine variant | `POST /variant_sets/{set_id}/variants/{idx}/refine` | Улучшить по инструкции | Пользователь | Variant |
| Delete variant | `DELETE /variant_sets/{set_id}/variants/{idx}` | Удалить вариант | Пользователь | 204 |
| Get job | `GET /generation_jobs/{id}` | Получить статус | Пользователь | GenerationJob |
| Stream job | `GET /generation_jobs/{id}/stream` | SSE progress | Пользователь | Event stream |
| Export set | `GET /exports/{set_id}/pdf|docx|zip` | Скачать материалы | Пользователь | File |
| Create share | `POST /share/variants/{variant_id}/share_links` | Создать public link | Пользователь | URL/slug |
| Public share | `GET /share/{slug}` | Открыть публичный вариант | Ученик | Public payload |
| Create class | `POST /classes` | Создать класс | Пользователь | Class |
| Replace members | `PUT /classes/{id}/members` | Список учеников | Пользователь | Members |
| Assign variants | `POST /variant_sets/{id}/assignments` | Распределить варианты | Пользователь | Assignment |
| Catalog | `GET /subjects/catalog` | Получить предметы | UI | Catalog |
| Stats summary | `GET /stats/summary` | Агрегаты | Пользователь | Summary |

## 5. Ключевые контракты запросов

### `POST /tasks`

Обязательные поля: `title`, `subject`, `original_text`.

Опциональные: `grade_level`, `course_slug`, `subject_catalog_version`, `source_type`, `original_text_html`, `tags`.

Валидации: непустой title/text, допустимый source_type, соответствие каталогу при включенном rollout.

### `POST /variant_sets`

Обязательные поля: `task_id`, `n_variants`, `fixture_id`.

Опциональные: `expected_answer`, `variation_types`, `quality_mode`, `require_unique_answers`, `locked_fragments`, `number_range`, `params`.

Валидации:

- `n_variants` от 2 до 10;
- `quality_mode` in `fast|full`;
- `variation_types` из разрешенного списка;
- locked fragments ограничены по длине и количеству.

### `PATCH /variant_sets/{set_id}/variants/{idx}`

Поля: `content`, `content_html`, `answer`. Должно быть передано хотя бы одно поле.

### `POST /variant_sets/{set_id}/assignments`

Поля: `class_id`, опционально `members` и `seed`. Если `members` не переданы, используются активные участники класса.

## 6. Контракты ответов

### VariantSet

Ключевые поля: `id`, `task_id`, `n_variants`, `status`, `policy_name`, `policy_version`, `profile`, `quality_mode`, `variants`, `latest_job`.

### Variant

Ключевые поля: `id`, `idx`, `content`, `content_html`, `answer`, `judge_results_json`, `is_locked_by_user`.

### GenerationJob

Ключевые поля: `id`, `variant_set_id`, `status`, `step`, `error_code`, `error_detail`, `started_at`, `finished_at`, `llm_wallclock_ms`, `llm_calls_total`, `llm_calls_skipped`, `llm_tokens_total`.

## 7. Ошибки и отказные сценарии

| Код / тип | Условие | Что возвращается | Что делает клиент |
|---|---|---|---|
| 400 | Невалидные параметры | `detail` | Исправляет форму |
| 401 | Нет/невалидный JWT | `detail` | Перенаправляет на login |
| 403 | Чужой ресурс | `detail` | Показывает запрет доступа |
| 404 | Ресурс не найден | `detail` | Показывает empty/not found |
| 409 | Идемпотентность/race conflict | `detail` | Повторяет получение set/job |
| 429 | Rate limit | `Retry-After` | Просит подождать |
| 500 | Внутренний сбой | `detail` или job error | Показывает ошибку и request id |

## 8. События / асинхронные сообщения

SSE stream for generation job:

- `step`: текущий ключ шага `analyze`, `generate`, `variants_draft`, `judge`, `profile_check`, `repair`.
- `variants_draft`: сигнал, что можно подгрузить черновые варианты.
- `done`: финальный статус `ok`, `partial` или `failed`.

Polling fallback: `GET /generation_jobs/{id}` каждые 2 секунды.

## 9. Совместимость

Additive поля в ответах допустимы. Breaking changes: переименование enum values, удаление response fields, изменение диапазона `n_variants`, изменение структуры `judge_results_json` без миграции клиента.

## 10. Открытые вопросы

- Нужна ли формальная `/api/v1` namespace после MVP.
- Нужно ли переводить auth на httpOnly cookies.
- Нужно ли публичное API для внешних LMS-интеграций.

