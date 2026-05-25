# Каталог школьных предметов РФ (2026)

Источник правды в коде: [`apps/api/subjects/catalog.yaml`](../apps/api/subjects/catalog.yaml).

Версия каталога и нормативные ссылки отдаются API `GET /subjects/catalog` (опционально `?grade=1..11` для фильтра по классу).

## Нормативная база

- ФОП НОО — приказ N 372 (ред. 10.11.2025)
- ФОП ООО — приказ N 370 (ред. 10.11.2025)
- ФОП СОО — приказ N 371 (ред. 10.11.2025)
- Актуализация ФООП к 01.09.2026 — приказы N 729, N 808

Подробный план расширения: [`plan-all-russian-school-subjects-2026.md`](plan-all-russian-school-subjects-2026.md).

## Поля записи предмета

| Поле | Описание |
|------|----------|
| `slug` | Канонический идентификатор (`math`, `english`, `physics`, …) |
| `label` | Название для UI (русский) |
| `education_levels` | `noo`, `ooo`, `soo` |
| `grades` | Классы, где предмет идёт без выбора курса |
| `courses` | Курсы внутри предмета (алгебра, геометрия, …) |
| `required_status` | `required`, `conditional`, `profile_or_choice`, `required_transition` |
| `method_family` | Семейство политик/промптов (см. план §8) |

## Legacy slugs

Для совместимости с существующими задачами и goldset:

- `math` — математика (не `mathematics`)
- `english` — иностранный язык (демо A2–B1)

## Обновление каталога

1. Править `catalog.yaml`, bump `catalog_version`.
2. Прогнать `pytest tests/unit/test_subject_catalog.py -m fast`.
3. При смене семантики — обновить план и политики (отдельный PR).
