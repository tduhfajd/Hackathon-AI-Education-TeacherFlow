# Business Analysis Package

## 1. Stakeholder Map

| Stakeholder | Роль | Интерес | Решения / влияние |
|---|---|---|---|
| Учитель | Primary user | Экономия времени, качество вариантов, удобная выдача | Определяет пригодность продукта |
| Ученик | Recipient | Получить понятный индивидуальный вариант | Влияет на требования к share |
| Методист | Quality reviewer | Методическая корректность, сложность, инварианты | Влияет на policies/goldset |
| Заказчик / жюри | Sponsor/reviewer | Доказать ценность AI в образовании | Влияет на MVP narrative |
| Разработчик | Delivery team | Ясные требования, тестируемость | Влияет на реализацию |
| LLM-провайдер | External dependency | Доступность API и качество моделей | Влияет на риски |
| Инфраструктурный оператор | Operations | Деплой, секреты, мониторинг | Влияет на production readiness |

## 2. Glossary

| Термин | Определение | Недопустимая двусмысленность |
|---|---|---|
| Эталонное задание | Исходное задание учителя, от которого строятся варианты | Не является правильным ответом |
| Вариант | Сгенерированная версия задания с сохранением цели | Не просто перефразировка |
| Variant set | Набор вариантов одного эталона | Не класс и не экспорт |
| Профиль сложности | Структурированное описание сложности эталона | Не оценка ученика |
| Инвариант | Условие, которое должно сохраниться в каждом варианте | Не UI-locked fragment |
| Cheap gates | Детерминированные проверки без LLM | Не заменяют teacher review |
| Судья | LLM/детерминированный evaluator по одной оси качества | Не финальный педагогический эксперт |
| Repair | Перегенерация проблемных вариантов | Не ручная правка учителя |
| Share link | Публичная readonly ссылка на вариант | Не должна содержать ответы |
| Assignment | Распределение вариантов между учениками | Не оценивание работ |

## 3. Business Rules Catalog

| ID | Категория | Правило | Контекст | Последствие нарушения |
|---|---|---|---|---|
| BR-001 | Scope | Один generation request создает 2-10 вариантов | VariantSet | Запрос отклоняется |
| BR-002 | Quality | Вариант должен сохранять дидактическую цель и инварианты | Pipeline | repair/needs_review |
| BR-003 | Quality | Ответы вариантов должны быть уникальны, если включен `require_unique_answers` | Semantic check | repair/warn |
| BR-004 | Safety | Public variant_card не содержит ответ | Share | Запрет создания/выдачи |
| BR-005 | Ownership | Пользователь видит только свои private resources | API | 403/404 |
| BR-006 | Idempotency | Одинаковый generation input не создает дубль | POST /variant_sets | replay existing |
| BR-007 | Rate limit | Генерации ограничены на пользователя | Generate/regenerate | 429 |
| BR-008 | Catalog | Предмет и класс должны быть валидны по каталогу при enabled rollout | Task | validation error |
| BR-009 | Audit | Ручные изменения и exports должны фиксироваться | Variant/export | modification event |
| BR-010 | Assignment | Активные ученики получают варианты round-robin после shuffle | Assignment | warnings при повторах |

## 4. State Transition Rules

| ID | Сущность | Разрешенный переход | Условие | Запрещенный переход |
|---|---|---|---|---|
| BR-ST-001 | GenerationJob | queued -> running | Worker взял job | queued -> ok без running |
| BR-ST-002 | GenerationJob | running -> ok/failed/cancelled | Pipeline завершился/упал/отменен | failed -> ok |
| BR-ST-003 | VariantSet | pending -> ok/partial/failed | Job завершилась | ok -> pending |
| BR-ST-004 | ShareLink | active -> expired | expires_at в прошлом | expired -> active без новой ссылки |

## 5. Use Case Model

| ID | Use Case | Primary Actor | Цель | Приоритет | Требования |
|---|---|---|---|---|---|
| UC-001 | Зарегистрироваться и войти | Учитель | Получить workspace | Must | FR-001 |
| UC-002 | Создать эталон | Учитель | Сохранить задание | Must | FR-002, FR-003 |
| UC-003 | Сгенерировать варианты | Учитель | Получить комплект | Must | FR-004-FR-009 |
| UC-004 | Проверить и исправить вариант | Учитель | Довести качество | Must | FR-010-FR-012 |
| UC-005 | Экспортировать комплект | Учитель | Подготовить материалы | Must | FR-013 |
| UC-006 | Поделиться вариантом | Учитель/ученик | Выдать индивидуальную ссылку | Should | FR-014 |
| UC-007 | Управлять классом | Учитель | Хранить список учеников | Should | FR-015 |
| UC-008 | Назначить варианты ученикам | Учитель | Распределить раздатки | Should | FR-016 |
| UC-009 | Повторно использовать задания | Учитель | Работать с библиотекой | Could | FR-017 |
| UC-010 | Смотреть статистику | Учитель/заказчик | Оценить использование | Could | FR-018 |

### UC-003: Сгенерировать варианты

- Trigger: учитель нажимает “Сгенерировать”.
- Preconditions: пользователь авторизован, task создан, количество вариантов 2-10.
- Main success flow:
  1. Учитель выбирает параметры.
  2. API проверяет idempotency и rate limit.
  3. Создается generation_job.
  4. Pipeline выполняет analyze/generate/judge/repair.
  5. UI показывает результат.
- Alternative flows: cache hit analyzer; template path; fast mode без LLM-судей.
- Exception flows: rate limit, LLM validation error, job failed.
- Postconditions: variant_set сохранен со статусом ok/partial/failed.

### UC-006: Поделиться вариантом

- Trigger: учитель создает public link.
- Preconditions: variant существует и принадлежит пользователю.
- Main success flow:
  1. API создает slug.
  2. ShareLink сохраняется с `include_answers=false`.
  3. Учитель передает ссылку ученику.
  4. Ученик открывает readonly page.
- Exception flows: variant not found, expired link.
- Postconditions: view_count может увеличиться.

## 6. Domain Model

| Сущность | Определение | Бизнес-смысл | Кто использует |
|---|---|---|---|
| Учитель | Зарегистрированный пользователь | Создает и контролирует материалы | UI/API |
| Задание | Эталонный учебный материал | Основа генерации | Учитель, pipeline |
| Профиль сложности | Формализованная сложность | Контроль сопоставимости | Pipeline, UI |
| Вариант | Индивидуальная версия задания | Раздатка для ученика | Учитель, ученик |
| Набор вариантов | Результат запуска генерации | Комплект | Учитель |
| Класс | Группа учеников учителя | Контекст выдачи | Учитель |
| Назначение | Соответствие ученик-вариант | Управление раздатками | Учитель |
| Публичная ссылка | Readonly доступ | Доставка варианта ученику | Ученик |

Доменные инварианты:

- Вариант должен относиться ровно к одному variant_set.
- Variant idx уникален внутри set.
- Ответы являются teacher-only данными, кроме teacher exports.
- Assignment row должен ссылаться на ученика и вариант.
- AI verdict не заменяет решение учителя.

## 7. Acceptance Criteria Catalog

| ID | Связь | Критерий | Тип проверки | Expected Outcome | Negative Case |
|---|---|---|---|---|---|
| AC-001 | FR-001 | Пользователь может зарегистрироваться и войти | Integration | JWT returned, `/me` works | Duplicate email rejected |
| AC-002 | FR-002 | Task создается с валидным subject/grade | Integration | Task in list | Invalid catalog rejected |
| AC-003 | FR-005 | `POST /variant_sets` возвращает job ids | Integration | 202 + ids | n=1 rejected |
| AC-004 | FR-006 | UI/API может получить progress | Integration | job status updates | missing job 404 |
| AC-005 | FR-008 | Full mode запускает judging/voting | Unit/goldset | decisions persisted | bad variants repair |
| AC-006 | FR-010 | Regenerate обновляет один idx | Integration | target variant changed | чужой set forbidden |
| AC-007 | FR-011 | Manual edit сохраняет content_html | Integration | variant updated, event logged | empty patch rejected |
| AC-008 | FR-013 | PDF/DOCX export скачивается | Snapshot/integration | valid file response | unknown set 404 |
| AC-009 | FR-014 | Public share не содержит answer | Integration | answer absent | include_answers blocked |
| AC-010 | FR-016 | Assignment распределяет активных учеников | Unit/integration | rows created | no members -> warnings/empty |
| AC-011 | Quality | Goldset pass-rate >= 80% | CI gate | pass threshold | bad prompt fails |
| AC-012 | Quality | Antipattern reject-rate >= 80% | CI gate | reject threshold | weak judges fail |

## 8. User Stories

- Как учитель, я хочу загрузить эталонное задание, чтобы не перепечатывать материал вручную.
- Как учитель, я хочу выбрать количество вариантов, чтобы подготовить комплект под размер класса.
- Как учитель, я хочу видеть вердикты качества, чтобы быстрее понять, что требует проверки.
- Как учитель, я хочу исправить вариант вручную, чтобы сохранить педагогический контроль.
- Как учитель, я хочу экспортировать PDF/DOCX, чтобы использовать материалы офлайн.
- Как ученик, я хочу открыть свою ссылку, чтобы получить только мой вариант без лишних данных.
- Как методист, я хочу видеть методологию сложности, чтобы доверять генерации.

## 9. BA gaps

- Требуется formal privacy/retention policy.
- Требуется решение о поддержке ролей после MVP.
- Требуется business owner decision по strict-supported предметам.

