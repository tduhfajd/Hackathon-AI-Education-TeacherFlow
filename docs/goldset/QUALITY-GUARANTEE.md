# Гарантия качества по всем предметам каталога

## Что это значит для учителя

Для **каждого** предмета из `apps/api/subjects/catalog.yaml` (26 штук, 1–11 класс)
в репозитории есть хотя бы одна эталонная пара (сейчас **50** пар, цель по глубине — [`IDEAL-GOLDSET.md`](IDEAL-GOLDSET.md)) «задание → хороший вариант» в
`docs/goldset/<slug>/`.

Перед каждым merge request CI прогоняет эти пары через **живой GigaChat** и
требует **не менее 80%** приемлемых вариантов на каждую пару (режим `coverage`).

Если предмет в списке каталога — он **не «декоративный»**: качество генерации
по нему проверяется так же, как раньше проверялись только математика и английский.

Целевая модель «идеального камертона» (глубина по семьям методики, не тысячи YAML):
[`IDEAL-GOLDSET.md`](IDEAL-GOLDSET.md).

## Технически

| Элемент | Где |
|--------|-----|
| Список предметов | `catalog.yaml` |
| Эталоны | `docs/goldset/<slug>/*.yaml` |
| Кого блокирует CI | `docs/goldset/matrix.yaml` → `blocking_subject_dirs` (все 26 slug) |
| Порог | `tests/goldset.py` → `PASS_RATE_MIN = 0.8` |
| Команда локально | `make goldset` (`GOLDSET_TIER=coverage`) |
| Полный прогон | `make goldset-strict` |

## Что делать при добавлении нового предмета в каталог

1. Добавить slug в `catalog.yaml`.
2. Создать `docs/goldset/<slug>/…yaml` (см. `schema.md`).
3. Добавить slug в `blocking_subject_dirs` в `matrix.yaml`.
4. Прогнать live: `make goldset` и при смене промптов — `scripts/regen_goldset.py`.
5. Закоммитить кассеты в `tests/cassettes/` при использовании `LLM_BACKEND=recorded`.

## UI и prod

- `subjects_all_enabled=1` — все предметы видны в форме.
- Метка «бета» в UI означает, что **семья методики** ещё не в `validated_method_families`
  (сейчас math + english), а не то, что предмет «не тестируется».
- Полная гарантия CI = goldset по slug; бета-метка = честность про пороги policy family.
