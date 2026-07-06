<p align="center">
  <img src="apps/web/public/logo.png" alt="TeacherFlow" width="420" />
</p>

<h1 align="center">TeacherFlow</h1>

<p align="center">
  <strong>ИИ-генератор вариантов школьных заданий</strong><br/>
  Кейс 4 · Хакатон «ИИ для образования: автоматизация рутинных задач»
</p>

<p align="center">
  <img alt="Финалист хакатона" src="https://img.shields.io/static/v1?label=%D0%98%D0%98%20%D0%B4%D0%BB%D1%8F%20%D0%BE%D0%B1%D1%80%D0%B0%D0%B7%D0%BE%D0%B2%D0%B0%D0%BD%D0%B8%D1%8F&amp;message=%D1%84%D0%B8%D0%BD%D0%B0%D0%BB%D0%B8%D1%81%D1%82&amp;color=2f80ed&amp;style=for-the-badge">
  <img alt="Solo project" src="https://img.shields.io/static/v1?label=solo&amp;message=project&amp;color=111111&amp;style=for-the-badge">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white">
  <img alt="Next.js 14" src="https://img.shields.io/badge/Next.js-14-000000?style=for-the-badge&amp;logo=nextdotjs&amp;logoColor=white">
</p>

<p align="center">
  <a href="https://teacherflow.ru">teacherflow.ru</a> ·
  <a href="https://teacherflow.ru/help">Справка</a> ·
  <a href="https://teacherflow.ru/zakazchik">О проекте</a> ·
  <a href="https://teacherflow.ru/links">Ссылки</a> ·
  <a href="https://api.teacherflow.ru">API</a>
</p>

---

## О проекте

**TeacherFlow** — веб-сервис для учителей: по **эталонному заданию** создаёт **2–10 вариантов** той же сложности (другие числа, контекст и формулировки при сохранении дидактической цели и инвариантов).

| | |
|---|---|
| **Хакатон** | [«ИИ для образования»](https://sberclass.ru) — **СберОбразование** × **Школа 21** |
| **Кейс** | № 4 — «ИИ-генератор вариантов заданий» |
| **Автор** | **Евграфов Вадим** · macadamm · Белгородский кампус Школы 21 |
| **Контакты** | [@vadim_evgrafov](https://t.me/vadim_evgrafov) |
| **Портфолио** | https://vadimevgrafov.ru |
| **Репозиторий** | https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow |

**Продакшен:** [teacherflow.ru](https://teacherflow.ru) · [API docs](https://api.teacherflow.ru/docs) · [share](https://share.teacherflow.ru).

В UI — каталог школьных предметов (сначала **класс**, затем предмет по ФОП). Ядро с жёсткими YAML-политиками и **goldset**-контролем в CI: **математика 5–9**, **английский A2–B1**, **русский язык**; остальные предметы — с family-policies и пометкой «бета», по мере расширения фикстур.

---

## Хакатонный результат

Проект разработан для хакатона **«ИИ для образования: автоматизация рутинных задач»** от **СберОбразования** и **Школы 21**. TeacherFlow участвовал в **кейсе 4 — «ИИ-генератор вариантов заданий»** и вышел в финал. Проект был разработан в соло-формате: автор, продукт, backend, frontend, методология, CI/goldset и деплой — **Евграфов Вадим**.

| Достижение | Результат |
|------------|-----------|
| Статус | Финалист хакатона |
| Формат участия | Соло-проект |
| Кейс | № 4 — «ИИ-генератор вариантов заданий» |
| Организаторы | СберОбразование × Школа 21 |

### Сертификат

<p align="center">
  <img src="./docs/assets/certificates/ai-education-2026-finalist.png" alt="Диплом финалиста хакатона ИИ для образования" width="88%">
</p>

---

## Какую проблему решаем

Перед контрольной учителю нужно несколько **сопоставимых** вариантов одного задания: другие числа и контекст, без провала по сложности и без совпадения ответов. Плюс эталон и варианты должны **соответствовать методическим материалам** — методичке, КТП, критериям оценивания, школьным регламентам и инструкциям; чат с ИИ этого явно не проверяет. Ручная переписка в Word занимает **30–60 минут** на комплект.

TeacherFlow: эталон → **проверка по методматериалам** → анализ профиля сложности → генерация → проверки (детерминированные + LLM-судьи в полном режиме) → **проверка комплекта** → правка и экспорт PDF/DOCX / share для класса. Методические материалы загружаются в отдельный раздел; advisory-проверки эталона и набора вариантов fail-open и не блокируют генерацию.

---

## Решение в одном абзаце

1. **Ввод** — текст, TXT, PDF, DOCX, фото (OCR / GigaChat Vision).
2. **Анализатор** (GigaChat Pro) — профиль сложности, инварианты; кэш на `tasks.analyzed_json`.
3. **Генератор** — batched N вариантов; для простой числовой математики — **шаблон без LLM** (`template_numbers`).
4. **Контроль** — cheap gates + в режиме **«Полный»** три LLM-судьи и голосование; **«Быстрый»** — только gates (~30–60 с).
5. **Repair** — точечная перегенерация брака, бюджет **4 retry** на `variant_set`.
6. **Выдача** — библиотека, diff, TipTap, PDF/DOCX, публичные ссылки.

Методология: [`docs/difficulty-methodology.md`](docs/difficulty-methodology.md).  
Исследование: [`docs/research.md`](docs/research.md).  
Карточка прототипа (текст для сдачи): [`docs/Карточка_прототипа.md`](docs/Карточка_прототипа.md).

---

## Цепочка генерации

```mermaid
flowchart TD
  A[Эталон + ответ учителя] --> B[1. Анализатор]
  B --> C[2. Генератор]
  C --> D{Простая математика с числами?}
  D -->|да| E[Шаблон без LLM]
  D -->|нет| F[GigaChat Pro]
  E --> G[Черновик N вариантов]
  F --> G
  G --> H[3. Дешёвые проверки]
  H --> I[4. Три судьи]
  I --> J[5. Голосование + пороги YAML]
  J --> K{Есть брак?}
  K -->|да, попыток меньше 4| L[6. Починка только плохих]
  L --> I
  K -->|нет или лимит| M[Сохранить в БД]
```

Подробная схема для заказчика: [teacherflow.ru/zakazchik/pipeline](https://teacherflow.ru/zakazchik/pipeline).

---

## Скорость на тарифе GigaChat (1 поток)

Ускорение — за счёт **меньшего числа вызовов LLM**, не параллелизма: `UVICORN_WORKERS=1`, `LLM_CONCURRENCY=1`, `JUDGE_BATCH_MODE=1`, кэш анализа, batched-судьи, шаблон для числовых задач, режимы **Быстрый / Полный**.

| Режим | Суть |
|-------|------|
| **Быстрый** | Генерация + детерминированные проверки, без LLM-судей |
| **Полный** | Gates + 3 судьи + голосование + repair |

Ориентир после оптимизаций: **~3–8** LLM-вызовов на happy-path (было ~24), **~30–60 с** для N=7 в быстром режиме на проде.

---

## Для жюри: 60 секунд

1. [teacherflow.ru](https://teacherflow.ru) → регистрация (email + пароль).
2. **Новое задание** — класс **6** (15 предметов) или математика; текст эталона или загрузка PDF/DOCX/фото.
3. **Проанализировать** (профиль сложности) — по желанию; при наличии методичек — **проверка эталона по методматериалам**.
4. **Режим:** **Быстрый** для скорости демо; **Полный** — три судьи и голосование.
5. **Сгенерировать** 3–5 вариантов → карточки, блок **«Почему эти варианты равноценны»** (отпечаток по осям), детальный diff, вердикты.
6. **PDF/DOCX** или **Поделиться** ссылкой для класса (персональная ссылка со `slug`-токеном).

Демо-файлы (методички + скриншоты эталонов): [`demo-materials/`](demo-materials/README.md) в репозитории.

Развёрнутая презентация продукта: [teacherflow.ru/zakazchik](https://teacherflow.ru/zakazchik).  
Посадочная для QR в презентации: [teacherflow.ru/links](https://teacherflow.ru/links) (короткий путь: [/qr](https://teacherflow.ru/qr)).

---

## Ключевой функционал

| Возможность | Описание |
|-------------|----------|
| Генерация | 2–10 вариантов, прогресс SSE + polling |
| Контроль качества | Профиль 5 осей + судьи (полный режим) |
| Goldset gate | ~50 сцен + 9 антипаттернов; ≥80% / ≥80% на GigaChat в CI |
| Доказательство равноценности | Отпечаток сложности по осям + сводка судей на странице комплекта |
| Методматериалы | CRUD методичек/КТП; советник по эталону и комплекту (fail-open) |
| Экспорт | PDF, DOCX, ZIP; share без ответов (`slug` в ссылке — session-like ID раздачи) |
| Классы | Назначение вариантов ученикам |
| Справка | [/help](https://teacherflow.ru/help) с живыми демо в UI |

---

## LLM

Единый провайдер — **GigaChat** (Pro / Lite). Все вызовы через `apps.api.llm` (`LLM_BACKEND=fake|recorded|gigachat`).

| Роль | Модель (по умолчанию) |
|------|------------------------|
| Analyzer, Generator, OCR | GigaChat-2-Pro |
| Judges | GigaChat-2 (Lite) |

Промпты: `apps/api/prompts/*.md` (версии в frontmatter).

---

## Стек

| Слой | Технологии |
|------|------------|
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| Frontend | Next.js 14, Tailwind, shadcn/ui, TipTap |
| БД | PostgreSQL 16 |
| Инфра | Docker Compose (postgres, api, web; локально + nginx), Let's Encrypt |
| CI | GitLab CI, self-hosted runner |

---

## Структура репозитория

```
teacherflow/
├── apps/api/          # FastAPI, pipeline, LLM, prompts, policies
├── apps/web/          # Next.js UI + /help + /zakazchik
├── infra/             # Docker Compose, nginx
├── demo-materials/  # демо TXT-методички и скриншоты для жюри
├── docs/
│   ├── developer/     # руководство разработчика (engineering handbook)
│   ├── difficulty-methodology.md
│   ├── research.md
│   ├── Карточка_прототипа.md
│   ├── goldset/       # эталонные сцены для CI
│   └── antipatterns/  # кейсы, которые система должна отклонять
├── scripts/           # smoke, eval_prompt, regen_goldset, …
├── tests/             # unit, goldset, antipattern, cassettes
└── alembic/
```

---

## Быстрый старт (локально)

**Нужно:** Docker + Compose v2, Git, порты 3000, 5432, 8000, 8080 (локально через nginx).

```bash
git clone https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow.git
cd Hackathon-AI-Education-TeacherFlow
cp .env.example .env
# Минимум без GigaChat:
# LLM_BACKEND=fake
make dev
```

| URL | Назначение |
|-----|------------|
| http://localhost:8080 | Основной вход (nginx) |
| http://localhost:8000/docs | Swagger |

```bash
make smoke
# API_URL=http://localhost:8080/api make smoke
```

Проверка полного MVP-сценария (через API, без ручных кликов):

```bash
# локальный API по умолчанию http://localhost:8000
make smoke-e2e
# если API за nginx:
# API_URL=http://localhost:8080/api make smoke-e2e
```

`make smoke-e2e` проходит путь: регистрация пользователя → создание эталона →
генерация вариантов → экспорт PDF.

Для живой генерации — `GIGACHAT_AUTH_KEY` в `.env`, `LLM_BACKEND=gigachat`. На тарифе **1 поток** оставьте `UVICORN_WORKERS=1`, `LLM_CONCURRENCY=1`, `JUDGE_PARALLELISM=1`.

---

## Деплой (продакшен)

**Домены:** `teacherflow.ru` (web), `api.teacherflow.ru` (API, маршруты в `/`), `share.teacherflow.ru` (публичные раздатки).

На сервере с **Docker** и **nginx-proxy** + Let's Encrypt:

```bash
git clone https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow.git
cd Hackathon-AI-Education-TeacherFlow
cp .env.example .env
# Заполнить: POSTGRES_PASSWORD, JWT_SECRET, GIGACHAT_*, LETSENCRYPT_EMAIL,
# CORS_ALLOW_ORIGINS, NGINX_PROXY_NETWORK (имя сети proxy)
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
```

Проверка:

```bash
curl -s https://api.teacherflow.ru/healthz
curl -s https://api.teacherflow.ru/readyz
make smoke-deploy   # с ноутбука
```

Обязательные секреты и переменные — в [`.env.example`](.env.example). Файл `.env` не коммитить.

---

## Тестирование и качество

| Команда | Назначение |
|---------|------------|
| `make test-fast` | Unit-тесты < 5 с (pre-commit) |
| `make test` | Полный pytest |
| `make goldset-smoke` | Дымовой прогон на кассетах (не gate) |
| `make goldset` | Live gate на GigaChat (≥80% pass / ≥80% reject) |
| `make lint` | Ruff |

**Goldset** (`docs/goldset/`) — пары «эталон → хороший вариант» по каталогу предметов. **Antipatterns** (`docs/antipatterns/`) — заведомо плохие варианты. На каждом PR с изменением промптов/политик CI прогоняет gate на живой GigaChat.

См. также [`docs/goldset/README.md`](docs/goldset/README.md), [`docs/goldset/schema.md`](docs/goldset/schema.md).

---

## Документация в репозитории

| Документ | Содержание |
|----------|------------|
| [`docs/developer/`](docs/developer/) | **Руководство разработчика** — архитектура, backend, frontend, пайплайн, БД, тесты, деплой |
| [teacherflow.ru/links](https://teacherflow.ru/links) | Посадочная со всеми ссылками (продукт, жюри, техника, контакт) |
| [`docs/difficulty-methodology.md`](docs/difficulty-methodology.md) | Профиль сложности, судьи, голосование |
| [`docs/research.md`](docs/research.md) | Desk research: проблема, AIG, ограничения |
| [`docs/Карточка_прототипа.md`](docs/Карточка_прототипа.md) | Карточка прототипа для жюри |
| [`instructions-and-cases/Для-презентации.md`](instructions-and-cases/Для-презентации.md) | Структура слайдов + матрица соответствия требованиям |
| [`docs/goldset/`](docs/goldset/) | Эталонные сцены и матрица предметов |
| [`docs/antipatterns/`](docs/antipatterns/) | Антипримеры для CI |

Онлайн: [справка для учителей](https://teacherflow.ru/help), [материалы для заказчика](https://teacherflow.ru/zakazchik).

---

## Развитие инфраструктуры (не в MVP)

При горизонтальном масштабировании API (несколько воркеров, пиковая нагрузка вечером перед контрольной) планируется **Redis** (или аналог): общие rate limits, кэш результата анализа эталона, при необходимости — очередь фоновых задач. В текущей версии лимиты запросов и состояние генерации — **PostgreSQL** + in-process счётчики при `UVICORN_WORKERS=1`. Подробнее для заказчика: [Промышленная эксплуатация](https://teacherflow.ru/zakazchik/mat-production).

---

## Автор

**Евграфов Вадим** (macadamm) · Белгородский кампус **Школы 21**  
Портфолио: [vadimevgrafov.ru](https://vadimevgrafov.ru)  
Telegram: [@vadim_evgrafov](https://t.me/vadim_evgrafov)

Проект — хакатон **СберОбразование × Школа 21**, кейс **«ИИ-генератор вариантов заданий»**.

---

<p align="center">
  <sub>TeacherFlow — меньше рутины, больше методики.</sub>
</p>
