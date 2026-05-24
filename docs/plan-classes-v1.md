# План реализации: Классы v1 + Share по карточке

**Версия:** 1.0 (окончательная для старта кода)  
**Дата:** 2026-05-22  
**Статус:** этапы A–F реализованы (2026-05-24)  

**Связанные документы:** [`roadmap-assessment-cycle.md`](roadmap-assessment-cycle.md) (Phase 1, горизонт), [`difficulty-methodology.md`](difficulty-methodology.md), [`HACKATHON-CHECKLIST.md`](HACKATHON-CHECKLIST.md).

---

## 1. Решения, зафиксированные до кода

| # | Решение | Обоснование |
|---|---------|-------------|
| R1 | **Share только для одной карточки** (один вариант → одна ссылка) | Антисписывание, дистант, педагогика именного листа |
| R2 | **Публичная share никогда не содержит ответов** | README, feedback организаторов, ученический handout |
| R3 | **Публичная share не отдаёт все варианты и не показывает эталон** | Ученик видит только своё условие |
| R4 | **Комплект на печать = PDF/DOCX**, не share | Share — цифровая альтернатива одному листу |
| R5 | **Назначение ≠ генерация** | Random assign без LLM на hot-path |
| R6 | **Псевдонимы по умолчанию** | Минимизация ПДн; предупреждение при реальных ФИО |
| R7 | **Текущий share всего `variant_set` — убрать из UI** | После v1: API legacy или удаление в отдельном PR |

---

## 2. Цель v1 (одним абзацем)

Учитель после генерации N вариантов **раздаёт их классу**: создаёт/выбирает класс с псевдонимами, отмечает присутствующих, получает **честное случайное** назначение, **печатает** именные листы (PDF) и **отправляет ссылки** отсутствующим/на дистанте — **по одной карточке без ответов**. Журнал «ученик — вариант — ключ» остаётся только у учителя (экран + PDF ключа).

---

## 3. Вне scope v1

- LLM при раздаче, регенерация под класс
- Ручной drag ученика между вариантами (v1.1)
- Кабинет ученика, QR на бланке, загрузка фото работ (Phase 2 roadmap)
- Share «весь комплект» для учеников
- Публичный share с ответами / «для коллеги»
- Интеграция с ЭЖ, OAuth школьников
- Полноценная страница `/classes` с историей всех работ (минимум: CRUD + выбор в модале)

---

## 4. Пользовательские сценарии

### 4.1 Основной (класс + печать + дистант)

1. Задание сгенерировано, `variant_set` в статусе ready.
2. **«Раздать классу»** → модал: выбрать класс или создать «5А».
3. Список учеников: псевдонимы, чекбоксы **«На уроке»** (печать) / **«Дистанция»** (ссылка) — можно оба снять = не участвует.
4. **«Назначить»** → таблица: псевдоним | вариант № | На уроке | Дистанция | действия.
5. **Экспорт PDF** — только строки «На уроке» (именные листы) + отдельно **лист ключей** для учителя.
6. У строк «Дистанция» — **«Поделиться»** → URL в буфер; ученик открывает одну карточку без ответа.

### 4.2 Управление классами

- `/classes` — список классов, создание, переименование, удаление.
- Редактор состава: добавить/удалить строки, **«Сгенерировать N имён»**, импорт (см. §7).

### 4.3 Share без класса (упрощённый, опционально в v1)

Если назначение ещё не создано: на **карточке варианта** в UI задания — «Ссылка для ученика» → `POST` share на `variant_id` (тот же публичный endpoint). Приоритет UI — из таблицы назначения; кнопка на карточке — nice-to-have в этапе D.

---

## 5. Модель данных

### 5.1 Новые таблицы

```text
classes
  id              PK
  user_id         FK → users
  name            varchar(120)   -- «5А»
  created_at, updated_at

class_members
  id              PK
  class_id        FK → classes ON DELETE CASCADE
  display_name    varchar(120)
  sort_order      int
  created_at

variant_set_assignments
  id              PK
  variant_set_id  FK → variant_sets ON DELETE CASCADE
  class_id        FK → classes
  user_id         FK → users      -- денормализация владельца
  algorithm       varchar(32)    -- 'random_uniform'
  seed            varchar(64)    -- воспроизводимый shuffle
  created_at
  UNIQUE(variant_set_id, class_id)  -- один активный снимок на пару; пересоздание = новая строка или UPDATE по продуктовому решению (v1: последний assignment wins, GET latest)

assignment_rows
  id              PK
  assignment_id   FK → variant_set_assignments ON DELETE CASCADE
  member_id       FK → class_members
  variant_id      FK → variants
  variant_index   int            -- 1-based для UI
  on_site         bool default true   -- печать
  remote          bool default false  -- дистанция / share
  UNIQUE(assignment_id, member_id)
```

### 5.2 Share (переработка `share_links`)

Расширить существующую таблицу `share_links`:

```text
share_links (дополнительные поля)
  share_kind        varchar(32)  NOT NULL DEFAULT 'variant_card'
                    -- 'variant_card' | 'variant_set_legacy' (deprecated)
  variant_id        FK → variants nullable   -- обязателен для variant_card
  assignment_row_id FK → assignment_rows nullable  -- опционально, для отзыва/аудита
  include_answers   bool NOT NULL DEFAULT false
                    -- CHECK: variant_card => include_answers = false
```

**Правила:**

- Публичный `GET /share/{slug}` для `variant_card`: один `content`/`content_html`, **без** `answer`, **без** `original_text`, **без** списка других вариантов.
- `variant_set_legacy`: не создавать новые ссылки; существующие — либо 410 с миграционным сообщением, либо отдавать без ответов (минимальный fix в этапе A). **Рекомендация v1:** legacy GET убирает ответы и эталон; POST на весь set — **404/deprecated**.

### 5.3 Индексы

- `assignment_rows(assignment_id)`
- `share_links(slug)` unique (есть)
- `share_links(variant_id)` где нужен lookup

---

## 6. Алгоритм назначения

Вход: `variant_set` с вариантами `V`, активные `member_ids` (присутствует на уроке **или** дистанция).

1. `shuffle(member_ids, seed=assignment.seed)` — `random.Random(seed)` (не hash-only).
2. `variants_sorted = sorted(variants, key=idx)`.
3. Для `i, member_id` в enumerate(shuffled): `variant = variants_sorted[i % len(variants)]`.
4. Равномерность: при `N % V != 0` разница по числу учеников на вариант ≤ 1.
5. Если `len(active) > len(variants) * k` с повтором — UI warning: «Варианты повторяются».
6. Если `len(variants) > len(active)` — warning: «Не все варианты использованы».

**Перемешать заново:** новый `seed`, новые `assignment_rows` (новый `assignment_id` или replace rows — v1: новый assignment, `GET latest`).

**Без LLM**, wall-clock < 200 ms на 30 учеников.

---

## 7. Импорт состава класса

| Источник | Поведение |
|----------|-----------|
| **Сгенерировать N имён** | `POST /classes/{id}/members/generate-names?count=20` — пул псевдонимов |
| **Вставить список** | Textarea: по строке / через запятую |
| **TXT** | Одно имя на строку |
| **DOCX** | Параграфы как имена; без LLM |
| **CSV** | Колонка `display_name` (опционально v1.1) |

**Preview:** модал «будет добавлено 18 имён» → подтвердить.  
**LLM fallback** для кривого DOCX — **не в v1**.

---

## 8. API

### 8.1 Классы

| Метод | Путь | Назначение |
|-------|------|------------|
| `GET` | `/classes` | Список классов пользователя |
| `POST` | `/classes` | `{ name }` |
| `PATCH` | `/classes/{id}` | Переименование |
| `DELETE` | `/classes/{id}` | Удаление (каскад members) |
| `GET` | `/classes/{id}/members` | Состав |
| `PUT` | `/classes/{id}/members` | Замена списка `{ members: [{ display_name }] }` |
| `POST` | `/classes/{id}/members/generate-names` | `{ count }` → добавить псевдонимы |
| `POST` | `/classes/{id}/members/import` | multipart / `{ text }` preview+apply |

### 8.2 Назначение

| Метод | Путь | Body | Ответ |
|-------|------|------|-------|
| `POST` | `/variant_sets/{vs_id}/assignments` | `{ class_id, member_ids?, on_site_ids?, remote_ids?, seed? }` | assignment + rows |
| `GET` | `/variant_sets/{vs_id}/assignments/latest` | — | таблица rows + meta |
| `POST` | `/variant_sets/{vs_id}/assignments/{aid}/shuffle` | `{ seed? }` | новые rows |

`member_ids` по умолчанию = все active members класса; `on_site`/`remote` из чекбоксов UI.

### 8.3 Share (карточка)

| Метод | Путь | Назначение |
|-------|------|------------|
| `POST` | `/variants/{variant_id}/share_links` | Создать ссылку на карточку (auth, владелец task) |
| `POST` | `/assignment_rows/{row_id}/share_links` | То же + привязка к строке назначения |
| `GET` | `/share/{slug}` | Публично: **одна карточка**, без ответа |
| ~~`POST`~~ | ~~`/share_links` `{ variant_set_id }`~~ | **Deprecated** — убрать из UI; endpoint 410 или redirect doc |

**Публичный ответ (`variant_card`):**

```json
{
  "title": "Квадратные уравнения",
  "subject": "math",
  "student_label": "Мария К.",
  "variant_index": 3,
  "content": "...",
  "content_html": "...",
  "view_count": 1
}
```

### 8.4 Экспорт

| Метод | Путь | Назначение |
|-------|------|------------|
| `POST` | `/variant_sets/{vs_id}/assignments/{aid}/export` | PDF: `mode=handouts` (on_site rows) + `mode=answer_key` |

Расширение существующего export pipeline: payload с `rows: [{ display_name, variant, ... }]`.

---

## 9. UI

### 9.1 `/classes`

- Таблица классов, кнопка «Новый класс».
- Страница класса: редактор имён, импорт, генератор имён, предупреждение о псевдонимах.

### 9.2 `/tasks/[id]` — модал «Раздать классу»

- Шаг 1: выбор класса.
- Шаг 2: состав + чекбоксы **На уроке** / **Дистанция**.
- Шаг 3: таблица назначений.
- Действия: **Назначить / Перемешать**, **Скачать PDF (на уроке)**, **Скачать ключ**, колонка **Поделиться** (дистанция).

### 9.3 Публичная страница `/share/[slug]`

- Ветка по `share_kind` (или по форме ответа API).
- Заголовок работы, «Задание для: …», «Вариант N», один `HtmlContentView`.
- Без блока «Эталон», без списка вариантов, без ответа.
- Footer: TeacherFlow, «Только просмотр».

### 9.4 Удалить / скрыть

- Кнопку **«Поделиться»** на панели всего комплекта (`variant_set`) на `/tasks/[id]`.
- Текст в README уже говорит «без ответов» — выровнять с кодом.

---

## 10. Этапы реализации

Оценка суммарно: **9–13 dev-дней** (1 разработчик, знакомый с репо).

### Этап A — Share: карточка без ответов (1–1.5 дня)

**Цель:** исправить продуктовую ошибку до классов; подготовить схему share.

- [x] Миграция: `share_kind`, `variant_id`, `assignment_row_id`, constraint на `include_answers`.
- [x] `POST /variants/{id}/share_links` (`POST /assignment_rows/...` — этап D).
- [x] `GET /share/{slug}`: ветка `variant_card`; legacy без answers и без эталона; `POST /share_links` → 410.
- [x] Web: публичная страница карточки; кнопка «Поделиться» на `VariantCard`; убрана share всего set.
- [x] Tests: seeded integration + unit constraints (`tests/integration/test_share.py`, `tests/unit/test_share_routes.py`).

### Этап B — Скелет классов (2–3 дня)

- [x] Миграции `classes`, `class_members`.
- [x] CRUD API + `/classes` UI.
- [x] Генератор псевдонимов, paste import (без DOCX).

### Этап C — Назначение (2–3 дня)

- [x] Миграции `variant_set_assignments`, `assignment_rows` (+ FK `share_links.assignment_row_id`).
- [x] Алгоритм assign + `GET latest` + shuffle (`apps/api/classes/assign.py`, `routes/assignments.py`).
- [x] Модал «Раздать классу» на `/tasks/[id]` (`AssignToClassButton`).
- [x] Чекбоксы on_site / remote.

### Этап D — Share из строки назначения (0.5–1 день)

- [x] `POST /assignment_rows/{id}/share_links` с `student_label` из member на публичной странице.
- [x] Кнопка «Поделиться» в таблице назначения (только `remote`).
- [x] Copy в буфер + подтверждение «Ссылка скопирована».

### Этап E — PDF пакет (2–3 дня)

- [x] Export assignment handouts (имя на листе, один вариант).
- [x] Export answer key (таблица псевдоним | вариант | ответ).
- [x] UI: две кнопки экспорта в модале.

### Этап F — Полировка (1 день)

- [x] DOCX import имён (если успеваем).
- [x] Предупреждения V vs N, повтор вариантов.
- [x] Обновить `HACKATHON-CHECKLIST.md`, `roadmap` §3.6, smoke сценарий — см. [`smoke-classes-v1.md`](smoke-classes-v1.md), `make smoke-classes`.
- [x] `docs/hackathon-coverage-report.md` — уточнить 8.4 «персональная ссылка на карточку».

**Порядок:** A → B → C → D → E → F (D можно параллельно с E после C).

---

## 11. Тестирование

| Уровень | Что |
|---------|-----|
| `make smoke-classes` | Share + classes + assign + export payload (см. [`smoke-classes-v1.md`](smoke-classes-v1.md)) |
| `pytest -m fast` | Assign algorithm unit (shuffle, uniform distribution) |
| Integration | CRUD classes, assign 20/5, share row 404 без auth |
| Integration | Public share: нет поля answer в JSON |
| Manual | Дистант: ссылка в инкогнито, один вариант |
| Manual | PDF: 20 листов, на каждом имя + вариант, без ключей |

Goldset **не трогаем** — промпты и policy без изменений.

---

## 12. Критерии приёмки v1

### Классы и назначение

- [ ] Класс «5А» с 20 псевдонимами создаётся < 2 мин без импорта реальных ФИО.
- [ ] 5 вариантов, 20 активных учеников → каждый вариант 1–5 встречается 4 раза (±0).
- [ ] 3 ученика сняты с «На уроке» → PDF содержит 17 листов.
- [ ] Перемешать заново → новый mapping; повторный экспорт с тем же `assignment_id` стабилен.

### Share

- [ ] Ссылка из строки дистанта открывается без логина.
- [ ] На странице **один** вариант, **нет** ответа, **нет** других вариантов, **нет** эталона.
- [ ] Нельзя создать новую ссылку на весь `variant_set` из UI.
- [ ] Старые slug (legacy) не показывают ответы (или явно deprecated).

### Учитель

- [ ] Журнал «псевдоним | вариант | ключ» на экране и в PDF ключа.
- [ ] Ноль LLM-вызовов при назначении и share.

---

## 13. Безопасность и приватность

- Все мутации — JWT, `load_owned_task` / владелец `class.user_id`.
- Share slug: `secrets.token_urlsafe(16)` (как сейчас).
- TTL 30 дней по умолчанию.
- Публичный endpoint не отдаёт email, user_id, policy internals.
- Copy в UI про псевдонимы (152-ФЗ — не юридический текст, рекомендация).

---

## 14. Деплой и миграции

- Alembic migration в `apps/api/db/migrations/`.
- Backfill: существующие `share_links` → `share_kind='variant_set_legacy'`, `variant_id=NULL`.
- Deploy: `make migrate` на pet-server после merge; smoke `share` + один assign flow.

---

## 15. После v1 (не блокирует релиз)

| Item | Когда |
|------|-------|
| Ручная смена варианта у ученика | v1.1 |
| QR на PDF | Phase 2 |
| «Отправить ссылки всем дистанционным» пакетом | v1.1 |
| Удаление legacy `POST /share_links` | после 30 дней prod |
| Кнопка share на карточке без assign | этап D optional |

---

## 16. User stories (кратко)

- **US-1:** Создаю класс с псевдонимами без реальных ФИО.
- **US-2:** После генерации раздаю 5 вариантов на 20 учеников случайно и равномерно.
- **US-3:** Печатаю только присутствующих; ключ скачиваю отдельно.
- **US-4:** Отсутствующему отправляю ссылку — он видит только своё задание, без ответа.
- **US-5:** Не делюсь всем комплектом вариантов по одной ссылке.

---

*Документ готов к реализации. Старт кода: **Этап A** (share по карточке), затем **B → C → D → E → F**.*
