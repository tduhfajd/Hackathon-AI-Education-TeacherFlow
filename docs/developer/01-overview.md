# 1. Обзор проекта

## 1.1 Назначение

**TeacherFlow** — веб-сервис для учителей: по эталонному заданию генерирует **2–10 вариантов** с контролем сложности (профиль + политики YAML + LLM-судьи в полном режиме). Продукт создан в рамках хакатона СберОбразование × Школа 21 (кейс 4).

Продакшен: [teacherflow.ru](https://teacherflow.ru) · API: [api.teacherflow.ru](https://api.teacherflow.ru).  
Сводка ссылок: [teacherflow.ru/links](https://teacherflow.ru/links) ([/qr](https://teacherflow.ru/qr)).

## 1.2 Границы MVP (что в коде сейчас)

| В scope | Вне scope / позже |
|---------|-------------------|
| Регистрация email + JWT | SSO, роли админа |
| Создание задачи: текст, PDF, DOCX, PPTX, фото (OCR) | Полноценный LMS |
| Генерация 2–10 вариантов, fast/full quality | Горизонтальное масштабирование API |
| Редактирование варианта (TipTap), refine, regenerate | Redis (см. README «Развитие инфраструктуры») |
| PDF/DOCX/ZIP, публичные share-ссылки | |
| Классы и назначение вариантов ученикам | |
| Методматериалы + методсоветник (эталон / комплект) | Автопроверка решений ученика |
| Каталог предметов ФОП + family-policies | Все предметы с жёстким goldset |
| UI «Почему эти варианты равноценны» (отпечаток + судьи) | |
| Goldset gate в CI (математика, английский, русский + матрица) | |

## 1.3 Карта репозитория

```
teacherflow/
├── apps/
│   ├── api/                 # FastAPI: HTTP, pipeline, LLM, DB, exports
│   └── web/                 # Next.js 14 App Router
├── infra/                   # Docker, nginx, TLS cert bundle для GigaChat
├── docs/
│   ├── developer/           # ← это руководство
│   ├── difficulty-methodology.md
│   ├── research.md
│   ├── goldset/             # YAML-сцены для CI
│   └── antipatterns/
├── scripts/                 # smoke, eval_prompt, regen_goldset, help PDF, …
├── tests/                   # unit, integration, goldset.py, antipattern.py
├── alembic.ini              # → apps/api/db/migrations
├── pyproject.toml           # Python package + pytest markers
├── Makefile                 # dev, test, goldset, deploy
└── .gitlab-ci.yml           # CI на self-hosted runner
```

## 1.4 Стек (кратко)

| Слой | Технологии |
|------|------------|
| API | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2 async |
| UI | Next.js 14, React 18, TypeScript, Tailwind, shadcn/ui, TipTap, KaTeX |
| БД | PostgreSQL 16 (единственное персистентное хранилище в hot path) |
| LLM | GigaChat-2 Pro (analyzer, generator, OCR) / Lite (judges) |
| Инфра | Docker Compose; prod: nginx-proxy + Let's Encrypt |

## 1.5 Два «режима» документации

1. **Продуктовая** — README, `/help`, `/zakazchik` (для учителей и жюри).
2. **Инженерная** — `docs/developer/` (этот комплект) + методология + goldset.

Не путать с пользовательской справкой: статьи help живут в `apps/web/content/help/` и дублируются в PDF (`scripts/help_pdf_bodies.py`).

## 1.6 Ключевые инварианты (нарушать нельзя)

1. Все вызовы LLM — только через `apps.api.llm` (`LLMClient.call(schema=...)`).
2. Генерация — `asyncio.Task` + строка `generation_jobs`; UI polling/SSE. Не FastAPI `BackgroundTasks`, не Celery.
3. Идемпотентность создания set: `variant_sets.idempotency_key`.
4. Correlation ID: middleware `X-Request-ID` → логи и LLM.
5. Goldset/antipattern gate на PR при изменении промптов/политик: ≥80% / ≥80% на live GigaChat (если ключ в CI).

Подробнее: [10-conventions-and-workflow.md](10-conventions-and-workflow.md).
