# Data Model

## 1. Область модели данных

Документ описывает логическую и физическую модель данных MVP TeacherFlow. Уровень детализации достаточен для проектирования БД, API и тестов.

## 2. Основные сущности

| Сущность | Описание | Владелец | Жизненный цикл | Ограничения |
|---|---|---|---|---|
| User | Учитель | Auth domain | signup -> active | unique email |
| Task | Эталонное задание | User | create -> edit -> delete | belongs to user |
| VariantSet | Запуск генерации | Task | pending -> ok/partial/failed | n=2..10, idempotency |
| Variant | Один вариант | VariantSet | draft/create -> edit/regenerate/delete | unique idx per set |
| GenerationJob | Асинхронная работа | VariantSet | queued -> running -> ok/failed/cancelled | latest job по set |
| ShareLink | Публичная ссылка | VariantSet/Variant | create -> active/expired | unique slug, no answers for card |
| SchoolClass | Класс учителя | User | create -> edit -> delete | belongs to user |
| ClassMember | Ученик в классе | SchoolClass | create/import -> update/delete | display_name |
| VariantSetAssignment | Назначение set классу | User/Class/Set | create -> shuffle/recreate | seed, algorithm |
| AssignmentRow | Назначение ученика на вариант | Assignment | create -> export/share | unique member per assignment |
| ModificationEvent | Журнал изменений | User/Task/Set/Variant | append-only | event_type enum |

## 3. Атрибуты сущностей

### User

| Атрибут | Тип | Обязательность | Смысл | Ограничения |
|---|---|---|---|---|
| id | bigint | Да | Идентификатор | PK |
| email | string(320) | Да | Логин | unique |
| password_hash | string | Да | Hash пароля | bcrypt |
| created_at | timestamp | Да | Дата регистрации | server default |

### Task

| Атрибут | Тип | Обязательность | Смысл | Ограничения |
|---|---|---|---|---|
| id | bigint | Да | Идентификатор | PK |
| user_id | bigint | Да | Владелец | FK users |
| title | string(500) | Да | Название | non-empty |
| subject | string(50) | Да | Slug предмета | catalog slug |
| grade_level | int | Нет | Класс | 1-11 |
| course_slug | string | Нет | Курс внутри предмета | catalog course |
| subject_catalog_version | string | Нет | Версия каталога | e.g. 2026.1 |
| source_type | string | Да | text/pdf/docx/pptx/img | CHECK |
| source_blob_ref | string | Нет | Ссылка на исходный файл | optional |
| original_text | text | Да | Исходное задание | required |
| original_text_html | text | Нет | Rich text | sanitized |
| analyzed_json | JSONB | Нет | Кэш AnalyzerOutput | schema validated |
| tags | array/text JSON | Да | Теги/библиотека | default [] |
| pinned | bool | Да | Закрепление | default false |

### VariantSet

| Атрибут | Тип | Обязательность | Смысл | Ограничения |
|---|---|---|---|---|
| task_id | bigint | Да | Эталон | FK tasks |
| n_variants | int | Да | Количество вариантов | 2..10 |
| params_json | JSONB | Да | Параметры генерации | normalized |
| policy_name | string | Да | Примененная policy | versioned |
| policy_version | string | Да | Версия policy | required |
| prompt_versions_json | JSONB | Да | Версии prompts | required |
| analyzed_profile_json | JSONB | Нет | Снимок профиля | cache |
| status | string | Да | pending/ok/partial/failed | CHECK |
| idempotency_key | string | Нет | Anti-duplicate key | unique |

### Variant

| Атрибут | Тип | Обязательность | Смысл | Ограничения |
|---|---|---|---|---|
| variant_set_id | bigint | Да | Набор | FK |
| idx | int | Да | Индекс 0-based | unique per set |
| content | text | Да | Текст варианта | required |
| content_html | text | Нет | Rich text | sanitized |
| answer | text | Нет | Ответ | teacher-only |
| judge_results_json | JSONB | Нет | Вердикты | structured |
| judge_raw_responses_json | JSONB | Нет | Raw LLM | diagnostics |
| is_locked_by_user | bool | Да | Ручная фиксация | default false |

### GenerationJob

| Атрибут | Тип | Смысл |
|---|---|---|
| status | string | queued/running/ok/failed/cancelled |
| step | string/null | Текущий этап |
| attempt_count | int | Попытки |
| error_code | string/null | Код ошибки |
| error_detail | text/null | Деталь ошибки |
| llm_calls_total | int | Всего вызовов |
| llm_calls_skipped | int | Сэкономлено |
| llm_tokens_total | int | Токены |
| llm_wallclock_ms | int | Время LLM |

## 4. Связи между сущностями

| Сущность A | Связь | Сущность B | Кардинальность | Комментарий |
|---|---|---|---|---|
| User | owns | Task | 1:N | cascade delete |
| User | owns | SchoolClass | 1:N | cascade delete |
| SchoolClass | contains | ClassMember | 1:N | sorted |
| Task | has | VariantSet | 1:N | history of generations |
| VariantSet | has | Variant | 1:N | unique idx |
| VariantSet | has | GenerationJob | 1:N | latest job |
| VariantSet | has | ShareLink | 1:N | public access |
| VariantSet | assigned via | VariantSetAssignment | 1:N | to classes |
| VariantSetAssignment | has | AssignmentRow | 1:N | per member |
| AssignmentRow | references | Variant | N:1 | variant for student |
| ModificationEvent | references | Task/Set/Variant | N:1 | audit trail |

## 5. Правила целостности

- `users.email` уникален.
- `variant_sets.idempotency_key` уникален, если задан.
- `variants.variant_set_id + idx` уникальны.
- `assignment_rows.assignment_id + member_id` уникальны.
- `share_links.slug` уникален.
- `variant_card` share требует `variant_id` и запрещает `include_answers=true`.
- `source_type`, `status`, `event_type` ограничены CHECK constraints.

## 6. Правила владения и доступа

Источник истины: PostgreSQL для всех бизнес-сущностей; filesystem/media volume для изображений.

Читать и менять private data может только владелец user. Public share читает ограниченный readonly payload без JWT.

## 7. Жизненный цикл данных

Создание: через API routes.  
Обновление: task patch, variant edit/refine/regenerate, class members replace/import.  
Архивация: в MVP не выделена; удаление физическое с cascade для owner data.  
Удаление: task/class/variant удаляются через API; related rows каскадируются по FK.  
Срок хранения: требует human policy decision.

## 8. Производные представления / кэши

| Представление | Источник | Назначение | Ограничения |
|---|---|---|---|
| `tasks.analyzed_json` | AnalyzerOutput | Не гонять analyzer повторно | Может устареть после изменения текста |
| `variant_sets.analyzed_profile_json` | PipelineResult | Snapshot set-level profile | Не меняется после генерации |
| `judge_results_json` | judges/voting | UI verdicts | Схема должна быть совместима с клиентом |
| Stats summary | events/jobs/sets | Dashboard | Агрегаты зависят от полноты events |

## 9. Риски и пробелы

- Нужна политика retention для tasks, media и class member names.
- При расширении audit trail может понадобиться immutable event store.
- При больших rich-text/media объемах потребуется quotas и cleanup jobs.

