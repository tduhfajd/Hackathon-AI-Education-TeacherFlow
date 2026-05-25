<p align="center">
  <img src="apps/web/public/logo.png" alt="TeacherFlow" width="420" />
</p>

<h1 align="center">TeacherFlow</h1>

<p align="center">
  <strong>ИИ-генератор вариантов школьных заданий</strong><br/>
  Кейс 4 · Хакатон «ИИ для образования: автоматизация рутинных задач»
</p>

<p align="center">
  <a href="https://teacherflow.ru">teacherflow.ru</a> ·
  <a href="https://teacherflow.ru/help">Справка</a> ·
  <a href="https://api.teacherflow.ru/docs">API</a> ·
  <a href="docs/HACKATHON-DEMO.md">Демо</a> ·
  <a href="docs/HACKATHON-CHECKLIST.md">Чеклист</a> ·
  <a href="docs/hackathon-coverage-report.md">Покрытие кейса</a> ·
  <a href="docs/hackathon-closure-backlog.md">Бэклог 110/110</a>
</p>

---

## О проекте

**TeacherFlow** — веб-сервис для учителей, который принимает **эталонное задание** и генерирует **от 2 до 10 вариантов** той же сложности: другие числа, контекст и формулировки при сохранении дидактической цели, инвариантов и сопоставимой когнитивной нагрузки.

| | |
|---|---|
| **Хакатон** | [«ИИ для образования: автоматизация рутинных задач»](https://sberclass.ru) — совместная инициатива **СберОбразования** и **Школы 21** |
| **Кейс** | № 4 — «ИИ-генератор вариантов заданий» |
| **Автор** | **Евграфов Вадим** · ник **macadamm** · Белгородский кампус Школы 21 |
| **Контакты** | [@vadim_evgrafov](https://t.me/vadim_evgrafov) |
| **Репозиторий** | https://gitlab.vadimevgrafov.ru/learning/teacherflow |

Каталог **всех обязательных предметов РФ (1–11 класс)** в UI: сначала **класс**, затем
предметы по ФОП 2026 (например, **15 предметов в 6 классе**). Goldset gate (blocking):
**математика**, **английский**, **русский язык**; остальные — family-policies и
метка «бета» в форме. Сценарий для жюри: [`docs/HACKATHON-DEMO.md`](docs/HACKATHON-DEMO.md),
примеры заданий 6 класса: [`docs/grade-6-sample-tasks.md`](docs/grade-6-sample-tasks.md).
Расширение goldset — [`docs/goldset/ROADMAP.md`](docs/goldset/ROADMAP.md).

---

## Какую проблему решаем

Учитель регулярно готовит **несколько вариантов** одного задания — для контрольных, самостоятельных, пересдач, индивидуальной работы. Нужно:

- сохранить **тип задания** и **уровень сложности**;
- изменить **числа, контекст, порядок условий**, имена, единицы;
- избежать **совпадения ответов** и **нерешаемых** формулировок;
- не тратить **30–60 минут** на ручную переписку четырёх копий в Word.

Типичные обходные пути («поменять числа по шаблону 12, 24, 36…») дают слабую вариативность и риск **неравной сложности** — это прямой **приоритетный критерий** кейса 4.

**TeacherFlow** снимает рутину: учитель загружает эталон → система анализирует структуру и сложность → генерирует варианты → контролирует методику (детерминированные проверки и/или три LLM-судьи) → учитель сравнивает, правит, экспортирует PDF/DOCX для класса.

---

## Решение в одном абзаце

1. **Парсинг входа** — текст, TXT, PDF, DOCX, фото с OCR (GigaChat Pro vision).
2. **Анализатор** (GigaChat Pro) строит **профиль сложности** — 5 осей + предметные расширения; результат кэшируется на задаче (`tasks.analyzed_json`).
3. **Генератор** (Pro) создаёт N вариантов за один batched-вызов; для типовых задач «доля от числа» — **шаблонный AIG-path** без LLM (`template_numbers`).
4. **Контроль качества** — детерминированные **cheap gates** (числа, длина, дубликаты) + при режиме **«Полный»** три LLM-судьи (structural, difficulty, semantic) с **голосованием** (keep / warn / repair / needs_review). В режиме **«Быстрый»** LLM-судьи не вызываются — только gates и синтетические вердикты; UI это явно подписывает.
5. **Repair** — **точечная** перегенерация бракованных вариантов (`generate_single`), не весь комплект; бюджет **4 retry на variant_set**.
6. **UI** — прогресс (SSE + polling), **черновики вариантов до окончания судей**, карточки, diff с эталоном, TipTap, regen одного варианта, refine.
7. **Экспорт** PDF/DOCX, **библиотека**, **share-ссылки** на read-only раздатку.

Методология: [`docs/difficulty-methodology.md`](docs/difficulty-methodology.md).  
Исследование и AIG: [`docs/research.md`](docs/research.md).  
План ускорения (реализован): [`docs/pipeline-speed-optimization-plan.md`](docs/pipeline-speed-optimization-plan.md).

---

## Как мы решили проблему скорости (тариф GigaChat, 1 поток)

На production-тарифе GigaChat **нельзя ускорить** пайплайн параллелизмом: `UVICORN_WORKERS=1`, `LLM_CONCURRENCY=1`, `JUDGE_PARALLELISM=1`, интервал между запросами ~1.5 с. Очередь из 20+ последовательных `chat/completions` давала **2–3 минуты** на комплект из 7 вариантов.

**Стратегия:** не «больше потоков», а **меньше вызовов LLM** при сохранении методологического контроля.

### Диагностика «до»

Типичный happy-path (N=7, полный LLM-путь):

```
analyze(эталон)           → 1× Pro
generate(N)               → 1× Pro
analyze(profile) × N      → 7× Pro   ← скрытый долг
structural_judge × N      → 7× Lite
difficulty_judge × N      → 7× Lite
semantic_judge            → 1× Lite
────────────────────────────────────
Итого ≈ 24 последовательных слота в очереди
```

### Что внедрено (фазы P1–P4, май 2026)

| Инициатива | Суть | Эффект |
|------------|------|--------|
| **P1-A** Кэш analyzer | Профиль эталона в `tasks.analyzed_json`, повторная генерация без re-analyze | −1 Pro |
| **P1-B** Surgical repair | `generate_single` только для idx с `repair`, не весь набор | −десятки вызовов при 1–2 браках |
| **P1-C** Cheap gates | Детерминированные проверки до LLM-судей; skip judge при «очевидном pass» | −Lite на простых кейсах |
| **P1-D** Метрики | `generation_jobs.llm_calls_total` / `llm_calls_skipped` в UI | Прозрачность для учителя и жюри |
| **P3-A** Batched judges | `JUDGE_BATCH_MODE=1`: structural+difficulty батчами, не N×2 | 2 Lite вместо 14 |
| **P4-A** Template numbers | AIG для «найти 3/4 от 60» при стратегии только «Числа» | 0–1 Pro на generate |
| **P4-B** Progressive UI | Варианты на экране до завершения судей; экспорт после финала | UX «не пустой экран» |
| **P4-C** Быстрый / Полный | `quality_mode=fast` — gates без LLM-судей (~30–60 с); `full` — полный контроль | Предсказуемое время |

**Целевой порядок величины после оптимизаций:** **3–8 LLM-вызовов** на happy-path (vs ~24), wall-clock для N=7 в быстром режиме **~30–60 с** на проде (зависит от эталона и тарифа).

### Режимы для учителя

| Режим | Что происходит | Когда выбирать |
|-------|----------------|----------------|
| **Быстрый** | Генерация + детерминированные проверки, **без LLM-судей** | Черновик, пробный прогон, самостоятельная на уроке |
| **Полный** | Cheap gates + LLM-судьи + голосование + repair | Контрольная, печать, раздача классу |

В UI отдельные формулировки вердикта: в быстром режиме нет текста «консенсус 3 судей» — только «быстрые проверки без LLM-судей».

### One-liner для жюри

> TeacherFlow сокращает очередь из ~24 последовательных запросов к GigaChat до **3–8** за счёт гибридной методологии: шаблонная вариация чисел (AIG), кэш профиля эталона, batched-судьи, детерминированные пред-судьи и режим «Быстрый/Полный» — без отказа от 5-осевого профиля и золотого набора из 15 эталонов в CI.

Бенчмарк (локально / staging): `python scripts/benchmark_pipeline.py --n 7 --modes full,fast`.

---

## Демо и продакшен

| Ресурс | URL |
|--------|-----|
| Веб-приложение | https://teacherflow.ru |
| Справка (база знаний) | https://teacherflow.ru/help · [PDF](https://teacherflow.ru/help/teacherflow-help.pdf) |
| Публичная раздатка | https://share.teacherflow.ru/share/{slug} |
| API (OpenAPI) | https://api.teacherflow.ru/docs |
| Health | https://api.teacherflow.ru/healthz |

Локально после `make dev`: http://localhost:8080 (nginx), http://localhost:3000 (Next.js), http://localhost:8000 (API).

---

## Для жюри: 60 секунд

1. Откройте https://teacherflow.ru
2. **Зарегистрируйтесь** (или войдите, если уже создавали аккаунт): укажите **email** и **пароль** (минимум 8 символов) — подтверждение почты не требуется.
3. **«Новое задание»** — выберите **класс** (для вау-эффекта: **6** → 15 предметов), затем предмет; текст или [тестовый лист](docs/test-artifacts/README.md) (PDF/DOCX/**PPTX**/фото).
4. **Проанализировать** эталон (панель профиля сложности) — опционально до генерации.
5. **Режим проверки:** для демо скорости — **«Быстрый»** (~30–60 с, без LLM-судей); для методики — **«Полный»** (3 судьи + голосование).
6. Стратегии: базовые + расширенные (`order`, `units_names`, `step_reorder`); опционально **диапазон чисел** и **зафиксированные фрагменты** условия.
7. **Сгенерировать** 3–5 вариантов → карточки + diff; **На экран** — `/tasks/{id}/present`; **Статистика** — `/stats`.
8. **Полный** режим: бейджи structural / difficulty / semantic. На карточке — **История** и откат правки.
9. **Скачать** PDF/DOCX (с ключами / без) или **Поделиться** ссылкой.

Сценарий для записи: [`docs/HACKATHON-DEMO.md`](docs/HACKATHON-DEMO.md). One-pager исследования: [`docs/research-one-pager.md`](docs/research-one-pager.md).

**Развитие после MVP:** [`docs/roadmap-assessment-cycle.md`](docs/roadmap-assessment-cycle.md) — класс и раздача вариантов, диагностика пробелов, обратная связь ученикам и родителям, дозадачи (Phase 1 в коде: класс + random assign + PDF/share).

---

## Ключевой функционал

### Для учителя

| Возможность | Описание |
|-------------|----------|
| **Регистрация / вход** | Email + пароль, JWT в httpOnly-совместимой схеме (токен в клиенте) |
| **Новое задание** | Вставка текста или загрузка файла (до 10 МБ); [готовые тестовые листы](docs/test-artifacts/README.md) (PDF/DOCX/фото) |
| **OCR** | Распознавание с фото (rus+eng); при шумном OCR — fallback на GigaChat Vision |
| **Генерация** | 2–10 вариантов; прогресс (polling + SSE); **Быстрый** / **Полный** режим |
| **Стратегии вариации** | Мультивыбор: числа, контекст, синонимы (`variation_types`) |
| **Сравнение** | Карточки или **side-by-side diff** с эталоном |
| **Вердикты** | **Полный:** 3 LLM-судьи + голосование. **Быстрый:** детерминированные проверки (UI без «ложных судей») |
| **Прогрессивный UI** | Черновики вариантов видны до окончания проверки |
| **Редактирование** | TipTap-редактор условия и ответа, сохранение на сервер |
| **Перегенерация** | Один вариант заново без пересоздания всего комплекта |
| **Refine** | «Упростить формулировку», «другой контекст» — по текстовой инструкции |
| **Экспорт** | PDF и DOCX с подписями «Вариант 1…N», ответы для учителя |
| **Библиотека** | Поиск по названию, закрепление (pin) важных комплектов |
| **Share** | Ссылка на read-only раздатку с TTL (по умолчанию 30 дней) |
| **Справка** | Публичная `/help`: статьи с живыми демо UI, поиск, [PDF для офлайна](https://teacherflow.ru/help/teacherflow-help.pdf) |

### Для жюри и разработчиков

| Возможность | Описание |
|-------------|----------|
| **Goldset gate** | Blocking: math + english + russian_language (≥ 80% на GigaChat в CI); полный каталог — `make goldset-strict` |
| **Antipatterns** | 7 заведомо плохих кейсов — reject-rate ≥ 80% |
| **Идемпотентность** | Повторный запуск генерации с теми же параметрами не плодит дубликаты |
| **Rate limit** | 20 генераций/час на пользователя, 100 req/min на IP |
| **Изоляция данных** | Задания и комплекты привязаны к `user_id` |

---

## Как это устроено: пайплайн

```mermaid
flowchart TB
  subgraph input [Ввод]
    T[Текст / PDF / DOCX / OCR]
  end
  subgraph analyze [Анализ]
    A[Analyzer Pro\nкэш на Task]
  end
  subgraph gen [Генерация]
    G[Generator Pro\nbatched N]
    TN[Template AIG\nчисла без LLM]
  end
  subgraph gates [Пред-судьи]
    CG[Cheap gates\ndeterministic]
  end
  subgraph judges [Судьи — режим Полный]
    JB[Batched structural+\ndifficulty Lite]
    JS[Semantic Lite]
  end
  subgraph out [Итог]
    V[Voting + surgical repair]
    UI[Карточки / diff / export]
  end
  T --> A
  A --> G
  A --> TN
  G --> CG
  TN --> CG
  CG -->|quality_mode=full| JB --> JS --> V
  CG -->|quality_mode=fast| V
  V --> UI
```

**Профиль сложности (5 осей + предметные расширения):**

| Ось | Смысл |
|-----|--------|
| `steps` | Число шагов решения |
| `operations` | Набор операций |
| `bloom_level` | Уровень таксономии Блума |
| `lexical_complexity` | Длина и структура текста |
| `answer_form` | Форма ответа (число, текст, список…) |

**Голосование по варианту:** 3 судьи → `pass_count` → `ok` / `warn` / `repair` / `needs_review`. Комплект с `pass_rate` ниже порога уходит в repair (до лимита retry).

Подробнее: [`docs/difficulty-methodology.md`](docs/difficulty-methodology.md).

---

## LLM: какие модели и где

Единственный production-провайдер — **GigaChat** (Сбер). Все вызовы идут через `apps.api.llm.dispatcher.get_client()` — **без прямых HTTP из роутов**.

| `LLM_BACKEND` | Когда | Сеть |
|---------------|--------|------|
| `fake` | Unit-тесты, локальный dev без ключей | Нет |
| `recorded` | Детерминированный replay кассет | Нет |
| `gigachat` | Прод, CI goldset, отладка промптов | Да |

### Роли моделей (из `.env.example`)

| Роль | Модель по умолчанию | Назначение |
|------|---------------------|------------|
| Analyzer | `GigaChat-2-Pro` | Профиль сложности, инварианты |
| Generator | `GigaChat-2-Pro` | N вариантов задания |
| Judges (structural, difficulty, semantic) | `GigaChat-2` (Lite) | Методический контроль |
| Refine / repair | Pro / Lite по шагу | Точечная правка варианта |
| OCR (PNG/JPG) | `GigaChat-2-Pro` | Vision OCR на upload |
| Embeddings | `Embeddings` | Дешёвый dedup перед semantic judge |

### Биллинг и режимы

| Переменная | Hot-path (учитель ждёт) | CI / regen |
|------------|-------------------------|------------|
| `GIGACHAT_ASYNC=0` | Sync, ~3–5 с/вызов | — |
| `GIGACHAT_ASYNC=1` | — | Async, ~50% дешевле |

### Тарифный профиль GigaChat

Для тарифа GigaChat с **1 потоком одновременных запросов** production-конфиг работает в последовательном режиме:

| Переменная | Значение | Зачем |
|------------|----------|-------|
| `UVICORN_WORKERS` | `1` | один API-процесс, чтобы не было двух независимых лимитеров |
| `LLM_CONCURRENCY` | `1` | не больше одного фонового LLM-пайплайна одновременно |
| `JUDGE_PARALLELISM` | `1` | structural / difficulty / semantic проверки идут последовательно |
| `GIGACHAT_MIN_INTERVAL_S` | `1.5` | небольшой интервал между chat/completions запросами |
| `GIGACHAT_MAX_RETRIES` | `3` | мягкий retry/backoff при `429` и timeout |
| `PIPELINE_WALLCLOCK_SECONDS` | `300` | запас на полный режим N=10 |
| `JUDGE_BATCH_MODE` | `1` (prod) | batched structural+difficulty judges |
| `GIGACHAT_CA_BUNDLE` | system store в Docker | не `./infra/certs/...` внутри контейнера |

Это намеренная настройка для стабильности на тарифе **1 поток**. Ускорение — за счёт **меньшего числа вызовов** (см. раздел «Как мы решили проблему скорости»), а не разгона параллелизма.

Промпты с версионированием: `apps/api/prompts/*.md` (frontmatter `version`, `last_updated`).

---

## Стек технологий

| Слой | Технологии |
|------|------------|
| **Backend** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2, Alembic, asyncpg |
| **Frontend** | Next.js 14 (App Router), React 18, Tailwind CSS, shadcn/ui, TipTap |
| **LLM** | GigaChat API (OAuth2, Pro + Lite + Embeddings) |
| **БД** | PostgreSQL 16, Redis 7 |
| **Документы** | pypdf, python-docx, WeasyPrint, Jinja2 |
| **OCR** | GigaChat Pro vision, Pillow (валидация изображения) |
| **Инфра** | Docker Compose, nginx, Let's Encrypt (pet-server) |
| **CI** | GitLab CI, self-hosted runner (`docker`, `teacherflow`) |
| **Качество** | pytest, ruff, goldset + antipattern gate |

---

## Архитектура системы

```mermaid
flowchart TB
  subgraph client [Браузер учителя]
    WEB[Next.js 14\nteacherflow.ru]
  end
  subgraph edge [Edge]
    NGX[nginx-proxy +\nLet's Encrypt]
  end
  subgraph app [Docker Compose]
    API[FastAPI :8000]
    PG[(PostgreSQL)]
    RD[(Redis)]
  end
  subgraph external [Внешние сервисы]
    GC[GigaChat API]
    OCR[GigaChat Vision]
  end
  WEB --> NGX --> API
  API --> PG & RD
  API --> GC & OCR
```

**Домены (план D9):**

| Хост | Сервис |
|------|--------|
| `teacherflow.ru` | Next.js |
| `share.teacherflow.ru` | Публичные `/share/[slug]` |
| `api.teacherflow.ru` | FastAPI (маршруты в корне `/`, не `/api`) |
| `www.teacherflow.ru` | 301 → корень |

**Структура репозитория:**

```
teacherflow/
├── apps/
│   ├── api/          # FastAPI, pipeline, LLM, prompts, db
│   └── web/          # Next.js UI
├── infra/            # Docker, nginx, entrypoints
├── docs/             # methodology, research, goldset, deploy, test-artifacts, чеклист
├── instructions-and-cases/  # кейс, план, методология
├── scripts/          # eval_prompt, smoke, regen_goldset
├── tests/            # unit, goldset, antipattern, cassettes
└── alembic/          # миграции БД
```

Контракт для агентов и контрибьюторов: [`CLAUDE.md`](CLAUDE.md).

---

## Быстрый старт (локально, Docker) — для новичка

Нужно: **Docker Desktop** (или Docker Engine + Compose v2), **Git**, ~4 ГБ RAM, порты **3000, 5432, 6379, 8000, 8080** свободны.

### Шаг 1. Клонирование

```bash
git clone https://gitlab.vadimevgrafov.ru/learning/teacherflow.git
cd teacherflow
```

### Шаг 2. Переменные окружения

```bash
cp .env.example .env
```

Минимум для **первого запуска без GigaChat** (всё на `fake` — генерация из фикстур):

```env
LLM_BACKEND=fake
DATABASE_URL=postgresql+asyncpg://teacherflow:teacherflow_dev_password@localhost:5432/teacherflow
```

Для **живой генерации** добавьте из [Sber GigaChat Studio](https://developers.sber.ru/studio):

```env
LLM_BACKEND=gigachat
GIGACHAT_AUTH_KEY=<base64 client_id:client_secret>
GIGACHAT_SCOPE=GIGACHAT_API_B2B
GIGACHAT_ASYNC=0
```

Если тариф GigaChat показывает **1 поток одновременных запросов**, оставьте однопоточный профиль:

```env
UVICORN_WORKERS=1
LLM_CONCURRENCY=1
JUDGE_PARALLELISM=1
GIGACHAT_MIN_INTERVAL_S=1.5
GIGACHAT_MAX_RETRIES=3
PIPELINE_WALLCLOCK_SECONDS=300
```

> Секреты **никогда** не коммитьте. Файл `.env` уже в `.gitignore`.

### Шаг 3. Запуск стека

```bash
make dev
```

Поднимутся: Postgres, Redis, API (миграции + seed автоматически), Next.js, nginx.

| URL | Что открыть |
|-----|-------------|
| http://localhost:8080 | **Основной вход** (фронт + `/api/` → бэкенд) |
| http://localhost:3000 | Next.js напрямую |
| http://localhost:8000/docs | Swagger API |

Остановка: `Ctrl+C` в терминале с `make dev`.

### Шаг 4. Проверка здоровья

В **другом** терминале:

```bash
make smoke
# или через nginx:
API_URL=http://localhost:8080/api make smoke
```

Ожидается `OK` для `/healthz` и `/readyz`.

### Шаг 5. Первый сценарий

1. Откройте http://localhost:8080 → **Регистрация**.
2. **Новое задание** — вставьте текст (например: «Найдите 3/4 от числа 60») или загрузите файл из [`docs/test-artifacts/`](docs/test-artifacts/README.md) (самостоятельные работы: 4 комплекта × txt/docx/pdf/png/jpeg, по 10 заданий в листе).
3. Выберите **число вариантов** (2–10) → **Сгенерировать**.
4. Дождитесь завершения (прогресс на странице).
5. Переключите **«Сравнение diff»**, отредактируйте вариант, скачайте **PDF** или **DOCX**.

При `LLM_BACKEND=fake` ответы детерминированы (кассеты в `apps/api/prompts/fixtures/`).

### Шаг 6. Логи и отладка

```bash
make logs          # все сервисы
docker compose -f infra/docker-compose.yml logs api -f
```

---

## Запуск без Docker (разработка API)

Для правки только бэкенда:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Postgres + Redis — отдельно (или только postgres из compose):
docker compose -f infra/docker-compose.yml up -d postgres redis

cp .env.example .env
# DATABASE_URL на localhost:5432 как в compose

alembic upgrade head
python -m apps.api.seed.policies
export LLM_BACKEND=fake
uvicorn apps.api.main:app --reload --port 8000
```

Фронт:

```bash
cd apps/web
npm install
npm run dev   # http://localhost:3000
```

---

## Деплой на сервер (продакшен)

Полная инструкция: [`docs/deploy.md`](docs/deploy.md).

Кратко на **pet-server** с уже настроенным `nginx-proxy`:

```bash
ssh pet-server
cd /path/to/teacherflow
git pull origin main
cp .env.example .env   # заполнить POSTGRES_PASSWORD, GIGACHAT_*, JWT_SECRET, LETSENCRYPT_EMAIL
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
```

Проверка с ноутбука:

```bash
make smoke-deploy
```

---

## Как пользоваться (сценарий учителя)

```mermaid
journey
  title Путь учителя в TeacherFlow
  section Подготовка
    Регистрация: 1: Учитель
    Новое задание: 2: Учитель
  section Анализ
    Загрузка эталона: 3: Учитель
    Парсинг/OCR: 4: Система
  section Генерация
    Параметры N вариантов: 5: Учитель
    Пайплайн LLM: 6: Система
    Судьи + голосование: 7: Система
  section Проверка
    Сравнение / diff: 8: Учитель
    Правка / refine: 9: Учитель
  section Выдача
    PDF / DOCX: 10: Учитель
    Share-ссылка: 11: Учитель
    Библиотека: 12: Учитель
```

1. **Создайте задание** на дашборде — текст или файл.
2. **Проверьте** распознанный текст после OCR (при загрузке фото).
3. Задайте **количество вариантов** (ползунок 2–10).
4. Нажмите **«Сгенерировать»** — не закрывайте вкладку; идёт фоновая job.
5. Оцените **бейджи судей** (зелёный / жёлтый). Откройте **diff**, если нужно увидеть отличия от эталона.
6. **Отредактируйте** спорный вариант или **перегенерируйте** только его.
7. **Скачайте** PDF для печати и DOCX для правок в Word.
8. При необходимости создайте **share-ссылку** для учеников (без ответов).
9. Комплект остаётся в **библиотеке** — найдите по названию, закрепите pin.

---

## Тестирование и качество

| Команда | Назначение |
|---------|------------|
| `make test-fast` | Pre-commit: unit < 5 с |
| `make test` | Полный pytest |
| `make goldset-smoke` | Дымовой прогон методологии на кассетах (без сети) — **не gate**, проверяет проводку |
| `make goldset` | Live gate на GigaChat (ключ в `.env` + `TF_ALLOW_LIVE_LLM`; CA: `infra/certs/`) |
| `make eval-prompt PROMPT=analyzer FIXTURE=m01` | Один промпт × одна фикстура |
| `make lint` | Ruff |
| `make help-pdf` | Пересборка PDF справки (`public/help/teacherflow-help.pdf`) |

Goldset и antipattern — **блокирующий gate** в live CI на GigaChat: pass-rate ≥ 80% / reject-rate ≥ 80%. Локально без ключа `make goldset-smoke` прогоняет только записанные кассеты — это дымовой тест проводки, не gate.

**Тестовые материалы для загрузки в UI** (парсер + OCR): [`docs/test-artifacts/README.md`](docs/test-artifacts/README.md) — математика 5–6 кл. и English A2, реалистичные СР по 10 заданий. Пересборка: `python3 scripts/generate_test_artifacts.py`.

### База знаний (справка)

Публичный раздел **без входа**: http://localhost:8080/help (в проде — https://teacherflow.ru/help). Офлайн-PDF: `/help/teacherflow-help.pdf`.

При правке текста статей в `apps/web/content/help/*.tsx` нужно **вручную** обновить тот же смысл в `scripts/help_pdf_bodies.py`, затем `make help-pdf` и закоммитить PDF перед релизом. Подробный чеклист: [`docs/help-center.md`](docs/help-center.md).

---

## Соответствие требованиям хакатона

**Подробный отчёт о покрытии кейса 4** (что готово, что частично, что осталось до сдачи):  
[`docs/hackathon-coverage-report.md`](docs/hackathon-coverage-report.md)

Пошаговый чеклист с галочками: [`docs/HACKATHON-CHECKLIST.md`](docs/HACKATHON-CHECKLIST.md)

### Краткая сводка (max 110 баллов)

| Категория | Max | Оценка | Комментарий |
|-----------|-----|--------|-------------|
| Исследование + карточка | 10 | ~7/10 | [`docs/research.md`](docs/research.md), [`docs/Карточка_прототипа.md`](docs/Карточка_прототипа.md); PDF для сдачи — экспорт |
| Воспроизводимость сценария | 20 | ~18/20 | Прод: ввод → генерация → правка → PDF/DOCX → библиотека |
| Качество генерации | 20 | ~17/20 | GigaChat, 3 судьи (полный режим), goldset gate в CI |
| Гибкость | 10 | ~8/10 | N, стратегии, fast/full, regen; нет пресетов и locked fragments UI |
| Форматы вывода | 10 | ~9/10 | PDF, DOCX, share |
| Архитектура | 10 | ~10/10 | Docker, CI, деплой, структура репо |
| Безопасность | 10 | ~10/10 | JWT, rate limit, изоляция данных |
| Презентация | 10 | ~4/10 | README + прод сильные; **презентация и скринкаст — в работе** |

**Обязательные артефакты:** A3 (сервис) и A5 (репо) — **готово**. A1, A4 — **в работе**. A2 — текст карточки готов, нужен PDF по шаблону организаторов.

**Суммарная оценка готовности:** ~**83/110** по коду и продукту; +5–10 после медиа-артефактов.

---

## Переменные окружения (шпаргалка)

Полный список с комментариями: [`.env.example`](.env.example).

| Группа | Ключевые переменные |
|--------|---------------------|
| Режим | `LLM_BACKEND`, `APP_ENV` |
| GigaChat | `GIGACHAT_AUTH_KEY`, `GIGACHAT_SCOPE`, `GIGACHAT_ASYNC`, `GIGACHAT_MODEL_*`, `GIGACHAT_MIN_INTERVAL_S`, `GIGACHAT_MAX_RETRIES` |
| LLM-лимиты | `UVICORN_WORKERS`, `LLM_CONCURRENCY`, `JUDGE_PARALLELISM`, `PIPELINE_WALLCLOCK_SECONDS` |
| БД | `DATABASE_URL`, `REDIS_URL` |
| Auth | `JWT_SECRET`, `JWT_EXPIRES_MINUTES` |
| URL | `NEXT_PUBLIC_API_URL`, `CORS_ALLOW_ORIGINS` |
| OCR (PNG/JPG) | `GIGACHAT_MODEL_OCR` (GigaChat Pro vision; needs `GIGACHAT_AUTH_KEY`) |
| Prod | `POSTGRES_PASSWORD`, `LETSENCRYPT_EMAIL`, `NGINX_PROXY_NETWORK` |

---

## Документация

| Документ | Содержание |
|----------|------------|
| [`instructions-and-cases/task.md`](instructions-and-cases/task.md) | Формулировка кейса 4 |
| [`instructions-and-cases/plan.md`](instructions-and-cases/plan.md) | Roadmap и архитектурные решения |
| [`docs/difficulty-methodology.md`](docs/difficulty-methodology.md) | Профиль сложности, судьи, voting |
| [`docs/research.md`](docs/research.md) | Продуктовое исследование (desk research) |
| [`docs/HACKATHON-CHECKLIST.md`](docs/HACKATHON-CHECKLIST.md) | Чеклист на 110 баллов |
| [`docs/hackathon-coverage-report.md`](docs/hackathon-coverage-report.md) | Отчёт о покрытии кейса 4 |
| [`docs/pipeline-speed-optimization-plan.md`](docs/pipeline-speed-optimization-plan.md) | План и статус ускорения пайплайна |
| [`docs/Карточка_прототипа.md`](docs/Карточка_прототипа.md) | Карточка прототипа (текст) |
| [`docs/help-center.md`](docs/help-center.md) | Справка `/help`: правки статей, синхронизация PDF |
| [`docs/help-center-spec.md`](docs/help-center-spec.md) | ТЗ и фазы базы знаний (v1 на проде) |
| [`docs/deploy.md`](docs/deploy.md) | Деплой на pet-server |
| [`docs/day-0-proof-kit.md`](docs/day-0-proof-kit.md) | LLM-стратегия, goldset |
| [`docs/ci-runner-setup.md`](docs/ci-runner-setup.md) | GitLab CI runner |
| [`docs/test-artifacts/README.md`](docs/test-artifacts/README.md) | Тестовые СР для загрузки (PDF, DOCX, фото) |
| [`CLAUDE.md`](CLAUDE.md) | Контракты для AI-агентов |

---

## Автор

**Евграфов Вадим** (macadamm)  
Белгородский кампус **Школы 21**  
Telegram: [@vadim_evgrafov](https://t.me/vadim_evgrafov)

Проект подготовлен в рамках хакатона **СберОбразование × Школа 21**, кейс **«ИИ-генератор вариантов заданий»**.

---

<p align="center">
  <sub>TeacherFlow — меньше рутины, больше методики.</sub>
</p>
