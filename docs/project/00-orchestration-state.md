# Methodology Orchestration State

## current_stage

`stage-7: validation`

Пакет проектной документации доведен до финальной проверки. Входные данные для реконструкции baseline: существующий код проекта, README, developer-документация, модели БД, API-роуты, frontend API-клиент, пайплайн генерации, тесты, goldset и antipattern fixtures.

## allowed_next_stage

`human review / implementation handoff`

Следующий допустимый шаг: человеческое ревью пакета и утверждение его как проектной baseline-документации. После signoff пакет можно использовать как основание для сопровождения, защиты проекта, onboarding и дальнейшего roadmap-планирования.

## gate_status

`approved_with_gaps`

Документация достаточно полна для описания реализуемого MVP и связана с фактическими компонентами системы. Остаточные gaps не блокируют использование пакета, но требуют человеческого подтверждения: бизнес-метрики, точные SLA production-среды, политика хранения персональных данных и план масштабирования после MVP.

## human_signoff_required

`true`

Требуется подтверждение владельца проекта по следующим зонам:

| Вопрос | Область review | Блокирует ли использование |
|---|---|---|
| Подтвердить MVP-scope и список явных не-целей | scope | Нет |
| Подтвердить целевые метрики успеха и ожидаемую экономию времени учителя | facts | Нет |
| Подтвердить допустимость MVP-компромисса с JWT в localStorage | security | Нет, но важно для production roadmap |
| Уточнить срок хранения пользовательских материалов и медиа | compliance | Да для формальной privacy policy |
| Утвердить приоритеты roadmap после MVP | readiness | Нет |

## next_stage_input

Для human review передается полный пакет `docs/project/`:

- PDD и scope продукта;
- функциональные требования;
- архитектура и интеграционные границы;
- API, данные и UX-потоки;
- BA-слой: stakeholders, glossary, rules, use cases, acceptance criteria;
- delivery-план и стратегия тестирования;
- validation report со scoring.

## blocking_conditions

Нет блокеров для использования документации как baseline MVP. Для публичного production-хендовера остаются условия:

- зафиксировать политику обработки и хранения пользовательских данных;
- определить целевой SLA и порядок incident response;
- подтвердить legal/privacy формулировки для ученических публичных ссылок;
- определить, нужен ли перенос JWT из localStorage в httpOnly cookies до расширения аудитории.

## review_scope

Human review должен проверить:

- фактическую корректность описания предметной области;
- соответствие scope ожиданиям заказчика;
- допустимость архитектурных trade-offs;
- полноту acceptance criteria;
- готовность пакета к использованию как проектной документации.

## ba_handoff_state

BA-слой включен явно:

- stakeholder map;
- glossary;
- business rules catalog;
- use case model;
- domain model;
- data dictionary;
- acceptance criteria catalog;
- user stories для delivery-планирования.

Статус BA handoff: `sufficient_for_mvp_with_review`.

