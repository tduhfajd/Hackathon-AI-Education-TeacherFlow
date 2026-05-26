# Идеальный goldset TeacherFlow

> **Камертон, не партитура.** Цель — не описать все задания школы, а зафиксировать
> **типовые сцены**, по которым настраивается и проверяется универсальный pipeline
> (analyzer → generator → судьи → policies).

## Фокус хакатона (2026-05): математика + биология

Для **демо и скринкаста** глубокая калибровка только на двух предметах:

| Предмет | `method_family` | Цель goldset | Демо-задачи |
|---------|-----------------|--------------|-------------|
| **math** | `math` | 10–12 эталонов, стабильный live pass | [`hackathon-demo-tasks.md`](../hackathon-demo-tasks.md) М1–М2 (KaTeX), М4 запас |
| **biology** | `natural_science` | 3–5 эталонов (MC), + antipatterns по семье | Б1, Б2 в том же файле |

Остальные 24 slug каталога: **волна 0** (≥1 пара в CI) + бета в UI — без расширения «идеала» до сдачи.

**Жюри:** универсальное качество на каждой загрузке = pipeline; полный `make goldset` по всем
предметам = дорогая регрессия для разработки, не обещание качества на любом учебнике.
Углубление по семьям — **roadmap**, не блокер «функционал готов».

---

Текущий baseline (2026-05): **50 пар** в `docs/goldset/`, **26 slug** в CI blocking,
порог **≥80%** pass rate на live GigaChat. Это **волна 0** — «инструмент не расстроен
на каждом предмете».

**Идеальный goldset** — волны 1–3 ниже: глубина по **семьям методики** и **архетипам
заданий, а не по числу учебников.

---

## Три уровня зрелости

| Уровень | Что это | Сейчас | Идеал (цель) |
|--------|---------|--------|--------------|
| **0 — CI smoke** | ≥1 эталон на каждый catalog slug | ✅ 26/26 | сохранять |
| **1 — Family tuned** | 3–5 сцен на `method_family`, разные `answer_form` | math, english частично | все 12 семей |
| **2 — Production-grade** | + antipatterns по семье, стабильный live pass, policies не `_base` | math + english antipatterns | + `language_native`, `natural_science` |
| **3 — Validated UI** | семья в `validated_method_families` | math, `language_foreign` | +2–3 семьи после поля |

Метка «бета» в UI снимается на **уровне 3**, не когда дописали 1000 YAML.

---

## Архетипы (что включать в goldset)

Один архетип = один файл `*.yaml`. Не дублировать «ещё одну задачу про дроби», если уже есть архетип **numeric**.

| Код | `answer_form` | Когда брать | Пример |
|-----|---------------|-------------|--------|
| `choice` | выбор | Устойчиво в CI; большинство новых предметов | биология: царство грибов |
| `numeric` | число | math, физика (расчёт) | линейное уравнение |
| `open_short` | открытый | Пунктуация, короткий ответ | запятая при обращении |
| `text` | текст | Иностранный: предложение, перевод | Present Simple |
| `ordering` | список / порядок | История, информатика | порядок событий |
| `expression` | выражение | Алгебра (позже) | — |

**Правило идеала:** в каждой семье методики покрыть **минимум 2 архетипа**; для validated —
**3–5** сцен, включая один «ловушку» в `rejection_cases` на каждый частый `expected_reject_reason`.

---

## Целевая матрица (волна 1–2)

Числа — **целевое количество YAML** в goldset (не обязательно по одному файлу на slug).

| `method_family` | Slug(и) | Сейчас | Волна 1 | Волна 2 (идеал) |
|-----------------|---------|--------|---------|-----------------|
| `math` | math | 10 | 10 | 12–15 |
| `language_foreign` | english, second_foreign_language | 6 | 6 | 8–10 |
| `language_native` | russian_language, native_language | 4 | **6** | 8 |
| `literature` | literature, literary_reading, … | 6 | 6 | 8 |
| `natural_science` | biology, physics, chemistry, geography, world_around | 5 | **8** | 12 |
| `social_science` | history, social_studies, dnkr, orkse | 5 | 7 | 10 |
| `informatics` | informatics | 1 | 2 | 3 |
| `technology` | technology | 1 | 2 | 3 |
| `arts` | music, visual_arts | 3 | 4 | 5 |
| `safety` | obzr | 1 | 2 | 2 |
| `physical_education` | physical_education | 1 | 2 | 2 |
| `project` | individual_project | 1 | 2 | 2 |
| `generic` | elective_profile | 1 | 2 | 2 |

**Итого идеал волны 2:** ~75–90 пар (не 1000). CI время вырастет — гонять `make goldset`
перед merge и smoke по семьям между PR.

См. также `ideal_depth` в `matrix.yaml`.

---

## Чеклист одной идеальной пары

Скопируйте `TEMPLATE.yaml` и пройдите список:

1. **Дидактика:** один навык, один класс/уровень, реалистичный текст учителя.
2. **`expected_profile`:** все 5 общих осей; subject-specific только где нужно.
3. **`reference_variant`:** та же сложность, **другой** ответ и формулировка.
4. **`rejection_cases`:** 2–3 штуки, разные `expected_reject_reason` (не три раза `duplicate_phrasing`).
5. **Проверка live:** `pytest tests/goldset.py -k <fixture_id> --goldset-tier=strict` с `LLM_BACKEND=gigachat`.
6. **Кассеты:** после стабильного pass — `scripts/regen_goldset.py` для recorded/fake smoke.
7. **Antipattern (опционально):** если семья часто ломается — отдельный файл в `docs/antipatterns/`.

---

## Antipatterns (идеал)

Сейчас 7 файлов, почти все math/english. Идеал — **≥1 antipattern на каждый `expected_reject_reason`**
внутри validated-семей, плюс smoke по остальным:

| Причина | Есть | Добавить (волна 1) |
|---------|------|---------------------|
| `answer_collision` | math | russian MC |
| `step_delta` | math, english | language_native |
| `bloom_drift` | math | natural_science |
| `lexical_jump` | math | — |
| `duplicate_phrasing` | english | russian |
| `answer_unverifiable` | math | open_short (осторожно) |

---

## Волны работ (как создавать, не за один день)

### Волна 0 — сделано

- 26 blocking slug, `matrix.yaml` v2.0, `QUALITY-GUARANTEE.md`.

### Волна 1 — хакатон (только math + biology)

- Демо-задачи: [`hackathon-demo-tasks.md`](../hackathon-demo-tasks.md).
- Math: удержать/дополнить эталоны (уравнение, текстовая, проценты).
- Biology: b01, b02 + при необходимости 1–2 новых MC; live pass ≥80%.
- Локальный `make goldset` по `docs/goldset/math/` и `docs/goldset/biology/` перед скринкастом.
- CI: допустим smoke fake на MR; полный live — по желанию / перед релизом (см. `HACKATHON-DEMO.md`).

### Волна 1b — «камертон по остальным семьям» (post-hackathon)

- `TEMPLATE.yaml`, точечные сцены по семьям из таблицы ниже.
- Не блокирует сдачу хакатона.

### Волна 2 — глубина validated-кандидатов

- Довести `language_native` до 8 сцен → кандидат в `validated_method_families`.
- `natural_science`: по 2 сцены на slug физика/химия/география.
- Обновить `smoke_representatives` только на **стабильных** id.

### Волна 3 — не goldset, а продукт

- Метрики pass rate с prod по `subject_slug`.
- 3–5 интервью с учителями на семью (см. `docs/research.md`).
- Снятие бета-метки в UI по семье, не по slug.

---

## Чего идеальный goldset **не** делает

- Не заменяет pipeline на произвольной загрузке учителя.
- Не гарантирует качество на всех тысячах формулировок.
- Не требует live-прогона на каждый commit (есть `goldset-smoke` на кассетах).

---

## Команды

```bash
# Одна новая пара (после написания YAML)
TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 \
  pytest tests/goldset.py -k r03-participle-choice -q

# Вся волна 1 после набора файлов
make goldset

# Записать кассеты для fake-smoke
scripts/regen_goldset.py --fixture r03-participle-choice
```

---

## Связанные файлы

- `schema.md` — поля YAML
- `ROADMAP.md` — статус волн
- `matrix.yaml` — blocking + `ideal_depth`
- `TEMPLATE.yaml` — заготовка пары
- `docs/difficulty-methodology.md` — оси профиля
- `docs/plan-all-russian-school-subjects-2026.md` §4 — production-quality критерии
