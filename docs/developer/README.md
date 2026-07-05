# TeacherFlow — руководство разработчика

Техническая документация для инженеров, которые впервые открывают репозиторий: архитектура, модули, контракты, запуск, тесты и эксплуатация. Формат близок к **Engineering Handbook** / **Developer Documentation** в крупных open-source-проектах (отдельно от README для пользователей и от методологии для жюри).

**Аудитория:** backend/frontend-разработчик, DevOps, ML-инженер, который меняет промпты или политики.

**Язык:** русский в пояснениях; идентификаторы кода, пути и env — как в репозитории (английский).

---

## Как читать

| № | Документ | Когда нужен |
|---|----------|-------------|
| 1 | [Обзор проекта](01-overview.md) | Первое знакомство: продукт, границы MVP, карта репозитория |
| 2 | [Архитектура](02-architecture.md) | Контейнеры, потоки данных, async-генерация, безопасность |
| 3 | [Локальная разработка](03-local-development.md) | Docker, `.env`, миграции, типичные команды |
| 4 | [Backend (FastAPI)](04-backend.md) | Роуты, auth, слои `apps/api`, конфиг |
| 5 | [Frontend (Next.js)](05-frontend.md) | App Router, BFF, auth в браузере, ключевые экраны |
| 6 | [Пайплайн и LLM](06-pipeline-and-llm.md) | Analyzer → generator → judges → voting → repair |
| 7 | [База данных](07-database.md) | Модели, JSONB, Alembic |
| 8 | [Тестирование и качество](08-testing-and-quality.md) | pytest, goldset, antipatterns, CI |
| 9 | [Деплой и эксплуатация](09-deployment-and-operations.md) | prod compose, health, smoke, наблюдаемость |
| 10 | [Конвенции и workflow](10-conventions-and-workflow.md) | Коммиты, PR, что нельзя ломать, расширение системы |

**Смежные документы в репозитории (не дублируются здесь полностью):**

| Путь | Содержание |
|------|------------|
| [`docs/difficulty-methodology.md`](../difficulty-methodology.md) | Профиль сложности, оси, пороги судей |
| [`docs/research.md`](../research.md) | Исследование проблемы и AIG |
| [`docs/goldset/`](../goldset/) | Эталонные сцены для gate |
| [`docs/antipatterns/`](../antipatterns/) | Кейсы, которые система обязана отклонять |
| [`.env.example`](../../.env.example) | Контракт переменных окружения |
| [`README.md`](../../README.md) | Публичное описание продукта и quick start |
| [teacherflow.ru/links](https://teacherflow.ru/links) | Посадочная со всеми ссылками (QR: `/qr`) |

Локально могут быть **не в git** (см. `.gitignore`): `CLAUDE.md`, `DESIGN.md`, `instructions-and-cases/`, часть `docs/*.md`. При полном клоне у автора они дополняют этот handbook.

---

## Минимальный onboarding (30 минут)

```bash
git clone https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow.git
cd Hackathon-AI-Education-TeacherFlow
cp .env.example .env   # LLM_BACKEND=fake по умолчанию
make install
make dev               # postgres + api + web + nginx
make seed              # alembic + seed policies
make test-fast
make smoke             # API_URL=http://localhost:8080/api при необходимости
```

Дальше: [03-local-development.md](03-local-development.md) → [06-pipeline-and-llm.md](06-pipeline-and-llm.md) → при изменении промптов `make goldset`.

---

## Глоссарий (кратко)

| Термин | Значение |
|--------|----------|
| **Эталон / reference task** | Исходное задание учителя (`tasks`) |
| **Variant set** | Запуск генерации N вариантов с параметрами и политикой |
| **Difficulty profile** | 5-осевой профиль сложности эталона (analyzer) |
| **Policy** | YAML с порогами и осями (`apps/api/policies/`) |
| **Goldset** | Набор пар «эталон → хороший вариант» для регрессии |
| **Antipattern** | Заведомо плохой вариант; gate требует reject |
| **Quality mode** | `fast` (только gates) / `full` (+ LLM-судьи) |
| **Methodical material** | Загруженная методичка/КТП (`methodical_materials`) |
| **Methodical check** | Совещательный LLM-контур vs. материалы (эталон или комплект) |
| **Equivalence proof** | UI-блок отпечатка сложности + судьи на странице комплекта |
