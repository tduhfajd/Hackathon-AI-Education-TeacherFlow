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
  <a href="https://api.teacherflow.ru/docs">API</a> ·
  <a href="docs/HACKATHON-CHECKLIST.md">Чеклист хакатона</a>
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

Демо-предметы: **математика 5–9 класс** и **английский A2–B1**. Архитектура **subject-agnostic** — ядро рассчитано на расширение на другие предметы.

---

## Какую проблему решаем

Учитель регулярно готовит **несколько вариантов** одного задания — для контрольных, самостоятельных, пересдач, индивидуальной работы. Нужно:

- сохранить **тип задания** и **уровень сложности**;
- изменить **числа, контекст, порядок условий**, имена, единицы;
- избежать **совпадения ответов** и **нерешаемых** формулировок;
- не тратить **30–60 минут** на ручную переписку четырёх копий в Word.

Типичные обходные пути («поменять числа по шаблону 12, 24, 36…») дают слабую вариативность и риск **неравной сложности** — это прямой **приоритетный критерий** кейса 4.

**TeacherFlow** снимает рутину: учитель загружает эталон → система анализирует структуру и сложность → генерирует варианты → три LLM-судьи и голосование отсеивают брак → учитель сравнивает, правит, экспортирует PDF/DOCX для класса.

---

## Решение в одном абзаце

1. **Парсинг входа** — текст, TXT, PDF, DOCX, фото с OCR (Tesseract + опционально GigaChat Vision).
2. **Анализатор** (GigaChat) строит **профиль сложности** (шаги, операции, Bloom, лексика, форма ответа + расширения для math/english).
3. **Генератор** создаёт N вариантов с учётом профиля и инвариантов.
4. **Три судьи** (structural, difficulty, semantic) + **голосование** (pass / warn / repair / needs_review).
5. **Repair-loop** при необходимости перезапускает генерацию (бюджет retry на комплект).
6. **UI** — параллельные карточки, diff-сравнение с эталоном, правка в TipTap, перегенерация одного варианта, refine по инструкции.
7. **Экспорт** PDF и DOCX, **библиотека**, **публичные share-ссылки**.

Методология: [`docs/difficulty-methodology.md`](docs/difficulty-methodology.md).  
Продуктовое исследование: [`docs/research.md`](docs/research.md).

---

## Демо и продакшен

| Ресурс | URL |
|--------|-----|
| Веб-приложение | https://teacherflow.ru |
| Публичная раздатка | https://share.teacherflow.ru/share/{slug} |
| API (OpenAPI) | https://api.teacherflow.ru/docs |
| Health | https://api.teacherflow.ru/healthz |

Локально после `make dev`: http://localhost:8080 (nginx), http://localhost:3000 (Next.js), http://localhost:8000 (API).

---

## Для жюри: 60 секунд

Всё уже готово, регистрироваться и ничего загружать не нужно.

1. Откройте https://teacherflow.ru
2. Войдите:
   - **Email:** `judge@teacherflow.ru`
   - **Пароль:** `judge`
3. В библиотеке уже есть закреплённое задание **«Демо: дроби»** — откройте его.
4. Посмотрите 3 готовых варианта со всеми вердиктами судей (structural / difficulty / semantic) и side-by-side diff с эталоном. Это — кэшированный канонический пример (фикстура `m01`), он же используется в скринкасте; результат идентичный и не зависит от живого LLM.
5. Хотите проверить генерацию на своём задании? Создайте новое в той же сессии — оно пойдёт через GigaChat Pro+Lite в реальном времени (≤60 сек).

> Аккаунт `judge@teacherflow.ru` создаётся идемпотентно командой `make seed-judge` (см. ниже) и переживает рестарт инфраструктуры.

---

## Ключевой функционал

### Для учителя

| Возможность | Описание |
|-------------|----------|
| **Регистрация / вход** | Email + пароль, JWT в httpOnly-совместимой схеме (токен в клиенте) |
| **Новое задание** | Вставка текста или загрузка файла (до 10 МБ); [готовые тестовые листы](docs/test-artifacts/README.md) (PDF/DOCX/фото) |
| **OCR** | Распознавание с фото (rus+eng); при шумном OCR — fallback на GigaChat Vision |
| **Генерация** | 2–10 вариантов, асинхронно с прогрессом (polling + SSE) |
| **Сравнение** | Режим карточек или **side-by-side diff** с эталоном |
| **Вердикты судей** | Бейджи structural / difficulty / semantic на каждом варианте |
| **Редактирование** | TipTap-редактор условия и ответа, сохранение на сервер |
| **Перегенерация** | Один вариант заново без пересоздания всего комплекта |
| **Refine** | «Упростить формулировку», «другой контекст» — по текстовой инструкции |
| **Экспорт** | PDF и DOCX с подписями «Вариант 1…N», ответы для учителя |
| **Библиотека** | Поиск по названию, закрепление (pin) важных комплектов |
| **Share** | Ссылка на read-only раздатку с TTL (по умолчанию 30 дней) |

### Для жюри и разработчиков

| Возможность | Описание |
|-------------|----------|
| **Goldset gate** | 15 эталонов (10 math + 5 english), pass-rate ≥ 80% на GigaChat в CI |
| **Antipatterns** | 7 заведомо плохих кейсов — reject-rate ≥ 80% |
| **DEMO_MODE** | Кэшированный EvaluationView при сбоях GigaChat на live-демо |
| **Идемпотентность** | Повторный запуск генерации с теми же параметрами не плодит дубликаты |
| **Rate limit** | 20 генераций/час на пользователя, 100 req/min на IP |
| **Изоляция данных** | Задания и комплекты привязаны к `user_id` |

---

## Как это устроено: пайплайн

```mermaid
flowchart LR
  subgraph input [Ввод]
    T[Текст / PDF / DOCX / OCR]
  end
  subgraph api [FastAPI]
    A[Analyzer\nпрофиль сложности]
    G[Generator\nN вариантов]
    J1[Structural Judge]
    J2[Difficulty Judge]
    J3[Semantic Judge]
    V[Voting + Repair]
  end
  subgraph llm [GigaChat]
    P[GigaChat-2 Pro]
    L[GigaChat-2 Lite]
    E[Embeddings]
  end
  subgraph store [Хранение]
    DB[(PostgreSQL)]
    R[(Redis)]
  end
  T --> A --> G
  G --> J1 & J2 & J3 --> V
  A & G & J1 & J2 & J3 -.-> P & L & E
  api --> DB & R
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
| OCR (fallback) | `GigaChat-2-Pro` | Vision при плохом Tesseract |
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
| `GIGACHAT_MAX_RETRIES` | `3` | мягкий retry/backoff при `429 Too Many Requests` и timeout |
| `PIPELINE_WALLCLOCK_SECONDS` | `300` | запас на 5-10 вариантов в однопоточном режиме |

Это намеренная настройка для стабильности: генерация 7-10 вариантов занимает дольше, зато не превышает лимит тарифа. Если в GigaChat подключён тариф с несколькими потоками, эти значения можно повышать согласованно: сначала `UVICORN_WORKERS`, затем `LLM_CONCURRENCY` и `JUDGE_PARALLELISM`, наблюдая за частотой `429`.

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
| **OCR** | Tesseract (rus+eng), Pillow |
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
    OCR[Tesseract / Vision]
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
python -m apps.api.seed.judge_user  # judge@teacherflow.ru / judge — для жюри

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
| `make goldset` | Live gate на GigaChat (перед PR; требует ключ) |
| `make eval-prompt PROMPT=analyzer FIXTURE=m01` | Один промпт × одна фикстура |
| `make lint` | Ruff |

Goldset и antipattern — **блокирующий gate** в live CI на GigaChat: pass-rate ≥ 80% / reject-rate ≥ 80%. Локально без ключа `make goldset-smoke` прогоняет только записанные кассеты — это дымовой тест проводки, не gate.

**Тестовые материалы для загрузки в UI** (парсер + OCR): [`docs/test-artifacts/README.md`](docs/test-artifacts/README.md) — математика 5–6 кл. и English A2, реалистичные СР по 10 заданий. Пересборка: `python3 scripts/generate_test_artifacts.py`.

---

## Соответствие требованиям хакатона

Ниже — сводка по [`docs/HACKATHON-CHECKLIST.md`](docs/HACKATHON-CHECKLIST.md).  
Статусы: **Готово** · **Частично** · **План** · **Артефакт** (документ/процесс, не код).

Легенда баллов (max 110): воспроизводимость 20, генерация 20, гибкость 10, вывод 10, архитектура 10, безопасность 10, исследование 10, презентация 10.

### Обязательные артефакты (A1–A5)

| ID | Артефакт | Статус | Где |
|----|----------|--------|-----|
| A1 | Презентация (9 блоков) | Артефакт | В работе |
| A2 | Карточка прототипа PDF | Частично | Текст: `methodology-run/prototype-card-fill-in.md` |
| A3 | Рабочий веб-сервис | **Готово** | https://teacherflow.ru + README |
| A4 | Скринкаст 5–7 мин | Артефакт | В работе |
| A5 | Репозиторий + README | **Готово** | Этот файл |

### Сводная таблица по категориям

| Категория | Max | Статус | Реализация в TeacherFlow |
|-----------|-----|--------|---------------------------|
| Продуктовое исследование и карточка | 10 | **Частично** | [`docs/research.md`](docs/research.md); PDF карточки — перенос |
| Воспроизводимость сценария | 20 | **Готово** | Полный путь: вход → генерация → правка → экспорт → библиотека |
| Качество генерации / LLM | 20 | **Готово (в проде)** | GigaChat + 3 судьи; live goldset gate (≥80% pass / ≥80% reject) подключён, погоняется на полный набор по мере записи кассет; промпты в репо |
| Гибкость параметров | 10 | **Частично** | N 2–10, правка, история в БД; пресеты типов вариации — **План** |
| Форматы вывода | 10 | **Готово** | PDF + DOCX + share; PPTX — **План** |
| Архитектура и код | 10 | **Готово** | Docker, README, структура `apps/`, CI |
| Безопасность | 10 | **Готово** | JWT, изоляция по user, rate limit, ключи server-side |
| Презентация и оформление | 10 | **Частично** | README + прод; слайды и скринкаст — отдельно |

### Детализация по ключевым пунктам кейса

| Пункт чеклиста | Статус | Комментарий |
|----------------|--------|-------------|
| **3.1** Ввод: текст, TXT, PDF, DOCX, OCR | **Готово** | `POST /tasks`, `POST /tasks/upload` |
| **3.1.6** Выбор из библиотеки | **Готово** | `/library` → открыть задание |
| **3.2** Анализ: предмет, тип, вариативные/инвариантные, сложность | **Готово** | Analyzer → `analyzed_json` в БД; UI — профиль в данных |
| **3.3.1** Вариантов 2–10 | **Готово** | UI + API validation |
| **3.3.2** Типы вариации (мультивыбор) | **Частично** | Заложено в промпт generator; отдельный UI чекбоксов — **План** |
| **3.3.3** Запрет менять части условия | **Частично** | `is_locked_by_user` при ручной правке; locked fragments в промпте — **План** |
| **3.3.5** Пресеты («только числа», «полная вариация») | **План** | |
| **3.4.2** Параллельное сравнение | **Готово** | Карточки + diff view |
| **3.4.3** Сравнение сложности | **Готово** | Difficulty judge + delta в бейджах |
| **3.5** Редактирование / перегенерация одного | **Готово** | PATCH variant, regen, refine |
| **3.6** PDF + DOCX + библиотека | **Готово** | `GET /exports/.../pdf|docx` |
| **4.x** Методическое качество | **Готово** | 5-осевой профиль + 3 судьи + goldset |
| **5.x** LLM GigaChat, промпты | **Готово** | Все вызовы через `LLMClient` |
| **5.12** PPTX парсинг | **План** | Не в task.md, опционально |
| **6.6** Подсветка различий | **Готово** | `react-diff-viewer-continued` |
| **6.10–6.11** Поиск и фильтр предмет/тема | **Частично** | Поиск по названию; фильтр subject/theme — **План** |
| **7.3** История версий | **Частично** | Jobs, variant_sets, timestamps; полный audit UI — **План** |
| **10.1–10.2** Rate limit + изоляция | **Готово** | `ratelimit.py` + `user_id` на всех сущностях |
| **9.5–9.6** README + настройка LLM | **Готово** | Этот документ + `.env.example` |

> Полный пошаговый чеклист с `[ ]` — в [`docs/HACKATHON-CHECKLIST.md`](docs/HACKATHON-CHECKLIST.md). По мере закрытия пунктов обновляйте таблицу выше.

---

## Переменные окружения (шпаргалка)

Полный список с комментариями: [`.env.example`](.env.example).

| Группа | Ключевые переменные |
|--------|---------------------|
| Режим | `LLM_BACKEND`, `DEMO_MODE`, `APP_ENV` |
| GigaChat | `GIGACHAT_AUTH_KEY`, `GIGACHAT_SCOPE`, `GIGACHAT_ASYNC`, `GIGACHAT_MODEL_*`, `GIGACHAT_MIN_INTERVAL_S`, `GIGACHAT_MAX_RETRIES` |
| LLM-лимиты | `UVICORN_WORKERS`, `LLM_CONCURRENCY`, `JUDGE_PARALLELISM`, `PIPELINE_WALLCLOCK_SECONDS` |
| БД | `DATABASE_URL`, `REDIS_URL` |
| Auth | `JWT_SECRET`, `JWT_EXPIRES_MINUTES` |
| URL | `NEXT_PUBLIC_API_URL`, `CORS_ALLOW_ORIGINS` |
| OCR | `OCR_BACKEND` (`tesseract` / `gigachat` / `auto`) |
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
