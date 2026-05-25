# План доработки TeacherFlow под все школьные предметы РФ 1-11 классов

Дата: 2026-05-25  
Skill: `plan-ceo-review` из `/Users/vadimevgrafov/Repo-skills/gstack/plan-ceo-review/SKILL.md`  
Режим применения skill: адаптированный отчет. Оригинальный skill требует интерактивный `AskUserQuestion`, которого нет в текущей среде, поэтому решения ниже зафиксированы как рекомендации без изменения кода.

## 1. Решение CEO

Цель "поддержать все предметы" нельзя решать как "добавить 20 option в select". Это приведет к красивому списку в UI и слабому качеству генерации. Правильный продуктовый ход: сделать **Subject Platform v1** - реестр предметов, классов, курсов, методических семейств и политик качества.

Рекомендация: идти по подходу **B - реестр предметов + базовая предметно-агностичная генерация + поэтапные subject packs**.

Почему:

- текущая БД уже хранит `tasks.subject` как свободную строку, значит миграция предметов может быть мягкой;
- API и web сейчас хардкодят только `math|english`, значит пользовательский вход закрыт;
- analyzer/generator schemas требуют math/english-specific поля, значит простая разблокировка UI сломает валидацию;
- `_base.yaml` уже существует и является правильной точкой входа для новых предметов;
- качество нужно наращивать волнами, иначе goldset перестанет быть честным.

## 2. Текущее состояние проекта

### Сильные стороны

- Архитектура пайплайна уже близка к предметно-расширяемой: `analyze -> generate -> cheap gates -> judges -> voting -> repair`.
- `tasks.subject` в модели БД свободный `String(50)`, не enum, см. `apps/api/db/models.py:165`.
- Есть базовая политика `_base.yaml`, а `resolve_policy_for_subject()` уже умеет падать на base для неизвестных предметов, см. `apps/api/policies/loader.py:103`.
- Есть кэш профиля задания, idempotency, фоновые jobs, черновики вариантов, экспорт PDF/DOCX, share, классы.
- Есть методологический контур: difficulty profile, profile distance, 3 судьи, goldset gate.

### Узкие места

- API создания задания ограничен `Subject = Literal["math", "english"]`, см. `apps/api/routes/tasks.py:40`.
- Web-клиент ограничен `export type Subject = "math" | "english"`, см. `apps/web/lib/api-client.ts:121`.
- Форма создания задания показывает только "Математика" и "Английский", см. `apps/web/components/tasks/task-create-form.tsx:107`.
- Analyzer schema допускает только `subject: Literal["math", "english", "unknown"]`, см. `apps/api/pipeline/schemas.py:45`.
- Analyzer/generator prompts явно таргетят `["math", "english"]`, см. `apps/api/prompts/analyzer.md:4` и `apps/api/prompts/generator.md:4`.
- `AnalyzerOutput` требует subject-specific поля только для math/english, а остальные предметы сваливаются в `unknown`, теряя доменную информацию.
- `validate_all_policies()` знает только `_base`, `math`, `english`, см. `apps/api/policies/loader.py:25`.
- Goldset gate ходит только по `docs/goldset/{math,english}`, см. `tests/goldset.py:46`.
- Help, README, демо-материалы и customer pages честно описывают только math 5-9 и English A2-B1.

### Состояние ветки

- Текущая ветка: `fix/latex-json-escapes-math-ui`.
- Base branch: `main`.
- Ветка уже отличается от main на 13 файлов, в основном LaTeX/math UI и тестовые артефакты.
- Есть stashes: `fix/analyzer-english-coercion: wip`, `fix/variant-editor-katex: gitignore local`.
- Перед реализацией предметной платформы лучше завершить или отделить текущий LaTeX diff, чтобы не смешивать высокий риск промптов с UI-ремонтом математики.

## 3. Нормативная рамка 2026

Источники:

- КонсультантПлюс: письмо Минпросвещения России от 02.03.2026 N 03-320 сообщает, что к 1 сентября 2026 года школы должны актуализировать ФООП по приказам N 729 и N 808: https://www.consultant.ru/law/hotdocs/93055.html
- КонсультантПлюс: ФОП НОО, приказ Минпросвещения России от 18.05.2023 N 372, редакция от 10.11.2025, федеральный учебный план НОО: https://www.consultant.ru/document/cons_doc_LAW_452094/725339fafc4825541987347dd13063cb61eff2d0/
- КонсультантПлюс: ФОП ООО, приказ Минпросвещения России от 18.05.2023 N 370, редакция от 10.11.2025, федеральный учебный план ООО: https://www.consultant.ru/document/cons_doc_LAW_452180/e6b28fb7167daf4018c0b588e38bf9237d561ca1/
- КонсультантПлюс: ФОП СОО, приказ Минпросвещения России от 18.05.2023 N 371, редакция от 10.11.2025: https://www.consultant.ru/document/cons_doc_LAW_452080/
- РБК по документу Минпросвещения: перечень обязательных предметов ООО 2026/2027 и новый предмет "Духовно-нравственная культура России": https://www.rbc.ru/rbcfreenews/68aaa4e89a794757bc8aca3a
- Гарант: приказ Минпросвещения России от 10.11.2025 N 808: https://base.garant.ru/413624918/

### Канонический реестр предметов для продукта

Нужно поддержать не только "предметы" в бытовом смысле, но и курсы внутри предметов. В продукте это лучше хранить как:

- `subject_slug` - канонический предмет;
- `course_slug` - курс внутри предмета, если есть;
- `grade_from`, `grade_to` - применимость;
- `required_status` - `required`, `conditional`, `profile_or_choice`;
- `education_level` - `noo`, `ooo`, `soo`;
- `method_family` - семейство проверок и генерации.

### НОО, 1-4 классы

Обязательная база для русскоязычного варианта ФУП НОО:

| Классы | Предмет |
|---|---|
| 1-4 | Русский язык |
| 1-4 | Литературное чтение |
| 2-4 | Иностранный язык |
| 1-4 | Математика |
| 1-4 | Окружающий мир |
| 4 | Основы религиозных культур и светской этики |
| 1-4 | Изобразительное искусство |
| 1-4 | Музыка |
| 1-4 | Труд (технология) |
| 1-4 | Физическая культура |

Условные предметы для вариантов с родным/государственным языком:

| Классы | Предмет |
|---|---|
| 1-4 | Родной язык и/или государственный язык республики РФ |
| 1-4 | Литературное чтение на родном языке |

### ООО, 5-9 классы

Обязательные и переходные предметы по федеральному учебному плану 2026:

| Классы | Предмет / курс |
|---|---|
| 5-9 | Русский язык |
| 5-9 | Литература |
| 5-9 | Иностранный язык |
| 5-6 | Математика |
| 7-9 | Алгебра |
| 7-9 | Геометрия |
| 7-9 | Вероятность и статистика |
| 7-9 | Информатика |
| 5-9 | История, включая историю России, всеобщую историю, историю родного края |
| 9 | Обществознание с 2026/2027 по актуализированному плану |
| 5-9 | География |
| 7-9 | Физика |
| 8-9 | Химия |
| 5-9 | Биология |
| 5-7 | Изобразительное искусство |
| 5-8 | Музыка |
| 5-9 | Труд (технология) |
| 8-9 | Основы безопасности и защиты Родины |
| 5-9 | Физическая культура |
| 5-7 | Духовно-нравственная культура России, с переходными часами по приказу N 808 |

Условные предметы:

| Классы | Предмет |
|---|---|
| 5-9 | Родной язык / государственный язык республики РФ |
| 5-9 | Родная литература |
| 5-9 | Второй иностранный язык |

### СОО, 10-11 классы

Для продукта нужно поддержать предметы ФОП СОО на базовом и углубленном уровне:

| Классы | Предмет / курс |
|---|---|
| 10-11 | Русский язык |
| 10-11 | Литература |
| 10-11 | Иностранный язык |
| 10-11 | Математика, включая алгебру и начала математического анализа, геометрию, вероятность и статистику |
| 10-11 | Информатика |
| 10-11 | История |
| 10-11 | Обществознание |
| 10-11 | География |
| 10-11 | Физика |
| 10-11 | Химия |
| 10-11 | Биология |
| 10-11 | Физическая культура |
| 10-11 | Основы безопасности и защиты Родины |
| 10-11 | Индивидуальный проект |

Условные/профильные:

| Классы | Предмет |
|---|---|
| 10-11 | Родной язык |
| 10-11 | Родная литература |
| 10-11 | Второй иностранный язык |
| 10-11 | Курсы по выбору и профильные углубления |

## 4. Что считать "поддержкой предмета"

Минимальная поддержка предмета:

1. Учитель может выбрать предмет и класс.
2. Задание создается через текст или файл без 422 по subject.
3. Analyzer возвращает не `unknown`, а канонический `subject_slug`.
4. Generator получает subject pack и сохраняет тип задания, язык, класс, формат ответа.
5. `_base` или предметная policy применяются и записываются в `variant_sets`.
6. UI показывает понятные русские labels.
7. Экспорт и share не теряют предмет/класс.
8. В tests есть хотя бы один smoke fixture предмета.

Production-quality поддержка предмета:

1. Есть subject-specific policy или method-family policy.
2. Есть минимум 3-5 goldset fixtures на разные типы заданий.
3. Есть antipattern fixtures для типовых провалов.
4. Есть prompt fixture/cassette для fake/recorded контуров.
5. Есть help/demo материал.
6. Есть метрики pass rate по предмету.

## 5. Архитектура целевого решения

```text
-------------------+        +-----------------------+
| Web task form    | -----> | /subjects/catalog     |
| grade + subject  |        | versioned registry    |
+---------+---------+        +-----------+-----------+
          |                              |
          v                              v
+-------------------+        +-----------------------+
| POST /tasks       | -----> | Task                  |
| subject_slug      |        | subject, grade, course|
+---------+---------+        +-----------+-----------+
          |                              |
          v                              v
+-------------------+        +-----------------------+
| Analyzer v2       | -----> | DifficultyProfile v2 |
| subject pack      |        | base + traits         |
+---------+---------+        +-----------+-----------+
          |                              |
          v                              v
+-------------------+        +-----------------------+
| Generator v2      | -----> | Variants + snapshots |
| method_family     |        | answer + profile      |
+---------+---------+        +-----------+-----------+
          |                              |
          v                              v
+-------------------+        +-----------------------+
| Policy resolver   | -----> | base / family / exact |
| by subject/course |        | policy                |
+---------+---------+        +-----------+-----------+
          |                              |
          v                              v
+-------------------+        +-----------------------+
| Judges + gates    | -----> | Voting / repair       |
| family-aware      |        | teacher-visible trust |
+-------------------+        +-----------------------+
```

## 6. Доменная модель

### Новый источник правды

Добавить `apps/api/subjects/catalog.yaml`.

Пример формы:

```yaml
catalog_version: "2026.1"
source_basis:
  - "ФОП НОО, приказ N 372, ред. 10.11.2025"
  - "ФОП ООО, приказ N 370, ред. 10.11.2025"
  - "ФОП СОО, приказ N 371, ред. 10.11.2025"
  - "Приказы N 729 и N 808, актуализация к 01.09.2026"

subjects:
  - slug: russian_language
    label: Русский язык
    education_levels: [noo, ooo, soo]
    grades: [1,2,3,4,5,6,7,8,9,10,11]
    required_status: required
    method_family: language_native

  - slug: mathematics
    label: Математика
    education_levels: [noo, ooo, soo]
    grades: [1,2,3,4,5,6,10,11]
    required_status: required
    method_family: math
    courses:
      - slug: algebra
        label: Алгебра
        grades: [7,8,9,10,11]
      - slug: geometry
        label: Геометрия
        grades: [7,8,9,10,11]
      - slug: probability_statistics
        label: Вероятность и статистика
        grades: [7,8,9,10,11]

  - slug: dnkr
    label: Духовно-нравственная культура России
    education_levels: [ooo]
    grades: [5,6,7]
    required_status: required_transition
    method_family: humanities_values
```

### Task fields

Короткий путь без рискованной миграции:

- оставить `tasks.subject` как `String(50)`;
- начать писать туда `subject_slug`;
- добавить nullable поля:
  - `grade_level: int | null`;
  - `course_slug: string | null`;
  - `subject_catalog_version: string | null`.

Почему не enum: нормативка и региональные языки будут меняться. Enum в БД создаст миграционный долг без качества.

## 7. Profile schema v2

Текущий `AnalyzerOutput` смешивает базовый профиль с math/english extensions. Нужно перейти к универсальной форме:

```python
class AnalyzerOutputV2(BaseModel):
    subject_slug: str
    course_slug: str | None
    grade_level: int | None
    method_family: Literal[
        "math",
        "language_native",
        "language_foreign",
        "literature",
        "social_science",
        "natural_science",
        "informatics",
        "arts",
        "technology",
        "physical_education",
        "safety",
        "project",
        "generic",
    ]
    steps: int
    operations: list[str]
    bloom_level: BloomLevel
    lexical_complexity: LexicalLevel
    answer_form: AnswerForm
    invariants: list[str]
    skills: list[str]
    knowledge_units: list[str]
    subject_traits: dict[str, Any]
```

Legacy compatibility:

- оставить `AnalyzerOutput` как alias/adapter на 1-2 релиза;
- при `math` и `english` сохранять старые поля для текущих tests;
- для новых предметов использовать `subject_traits`.

## 8. Method families вместо 20 уникальных политик сразу

Первый релиз должен ввести политики по семействам:

| Method family | Предметы | Главный контроль |
|---|---|---|
| `math` | математика, алгебра, геометрия, вероятность | числовой диапазон, решение, формулы |
| `language_native` | русский, родной язык | орфограмма/пунктограмма, тип языкового действия |
| `language_foreign` | иностранный, второй иностранный | CEFR, грамматика, лексика, register |
| `literature` | литературное чтение, литература, родная литература | текст, автор/произведение, тип анализа |
| `social_science` | история, обществознание, ДНКР, ОРКСЭ | фактология, период, понятия, причинность |
| `natural_science` | окружающий мир, биология, география, физика, химия | объект, явление, единицы, опыт/наблюдение |
| `informatics` | информатика | алгоритм, код, структура данных, формат ответа |
| `arts` | ИЗО, музыка | анализ/сравнение, терминология, творческий ответ |
| `technology` | труд (технология) | процесс, материалы, безопасность, последовательность |
| `physical_education` | физическая культура | техника, правила, нормативы, безопасность |
| `safety` | ОБЗР | сценарий, действия, безопасность, нормативность |
| `project` | индивидуальный проект | этап проекта, исследовательский навык, артефакт |

После этого добавлять exact subject policies только там, где family-policy дает слабое качество.

## 9. План реализации

### Фаза 0 - подготовка и развязка текущей ветки

Цель: не смешать LaTeX fix и предметную платформу.

Задачи:

- Завершить текущий diff `fix/latex-json-escapes-math-ui` или создать новую ветку `feat/subject-platform-2026` от чистого `main`.
- Зафиксировать baseline команд:
  - `pytest -m fast`;
  - frontend typecheck/lint, если есть;
  - `make goldset` только после prompt/policy изменений.
- Создать issue/plan tracking для предметной платформы.

Acceptance:

- нет несвязанных файлов в subject PR;
- plan принят как источник scope;
- goldset baseline известен до изменений.

### Фаза 1 - Subject Catalog v1

Цель: единый источник правды по предметам, классам и курсам.

Файлы:

- `apps/api/subjects/catalog.yaml`;
- `apps/api/subjects/loader.py`;
- `apps/api/subjects/schemas.py`;
- `tests/unit/test_subject_catalog.py`;
- `docs/subjects-russia-2026.md`.

Задачи:

- Описать все предметы из раздела 3.
- Добавить loader с валидацией:
  - slug уникален;
  - grades в диапазоне 1-11;
  - course grades не выходят за subject grades;
  - `required_status` только из разрешенного списка;
  - source_basis заполнен.
- Добавить endpoint `GET /subjects/catalog`.
- Добавить tests на полный набор обязательных предметов.

Acceptance:

- каталог возвращает все предметы 1-11;
- нет хардкода списка в UI;
- test проверяет наличие ДНКР, ОБЗР, ОРКСЭ, индивидуального проекта, родных языков как conditional.

### Фаза 2 - API разблокировка subject/grade/course

Файлы:

- `apps/api/routes/tasks.py`;
- `apps/api/db/models.py`;
- новая Alembic migration;
- `apps/web/lib/api-client.ts`;
- integration tests tasks/upload/library/share.

Задачи:

- Заменить `Subject = Literal["math", "english"]` на validated slug из catalog.
- Добавить `grade_level` и `course_slug` в create/upload task.
- Валидировать, что предмет доступен в выбранном классе.
- В upload route принимать новые поля.
- Library filters расширить по subject/grade/course.
- Не ломать существующие `math` и `english` задачи.

Acceptance:

- `POST /tasks` принимает `physics`, `russian_language`, `history`, `dnkr`;
- `POST /tasks` отклоняет `physics` в 5 классе, если курс недоступен;
- старые задачи без grade показываются и генерируются как раньше.

### Фаза 3 - AnalyzerOutput v2 и adapter

Файлы:

- `apps/api/pipeline/schemas.py`;
- `apps/api/pipeline/analyzer.py`;
- `apps/api/prompts/analyzer.md`;
- `apps/web/lib/analyzer-profile-display.ts`;
- `tests/unit/test_analyzer.py`.

Задачи:

- Ввести `AnalyzerOutputV2`.
- Сохранить обратную совместимость старых `math`/`english` fixtures.
- Передавать в analyzer subject pack: label, grade, course, method_family, allowed answer forms, expected skills.
- Убрать требование `subject` только `math|english|unknown`.
- Для новых предметов заполнять `subject_traits`, а не выдумывать math/english поля.

Acceptance:

- Analyzer валидирует `physics` без `numeric_range_class`;
- Analyzer валидирует `foreign_language` с CEFR/grammar в `subject_traits`;
- UI показывает "Предметная область" из catalog labels.

### Фаза 4 - Generator v2 с subject pack

Файлы:

- `apps/api/prompts/generator.md`;
- `apps/api/pipeline/generator.py`;
- `apps/api/pipeline/variation_types.py`;
- `tests/unit/test_generator_subject_pack.py`.

Задачи:

- Добавить переменную `{subject_pack_json}` в prompt.
- Описать generic правила для всех subject families.
- Ввести family-specific запреты:
  - история: не менять эпоху, дату, личность, если они invariant;
  - физика/химия: не менять единицы и закон без явной стратегии;
  - литература: не подменять автора/произведение;
  - языки: не менять проверяемую орфограмму/грамматику;
  - ОБЗР/технология/ФК: не создавать опасные инструкции.
- Добавить `variant.profile.method_family` в snapshot.

Acceptance:

- Генерация по `history`, `biology`, `russian_language` возвращает валидный JSON;
- prompt version bumped;
- `target_subjects` заменен на `all_school_subjects_ru_2026` или список families.

### Фаза 5 - Policies: family first

Файлы:

- `apps/api/policies/_base.yaml`;
- новые `apps/api/policies/families/*.yaml` или flat files;
- `apps/api/policies/loader.py`;
- `apps/api/pipeline/profile_distance.py`;
- `tests/unit/test_policies_loader.py`;
- `tests/unit/test_profile_distance.py`.

Задачи:

- Расширить `_POLICY_FILES` до discovery by glob.
- Поддержать policy selection order:
  1. exact subject + course;
  2. exact subject;
  3. method_family;
  4. `_base`.
- Ввести versioned policy refs для family.
- Расширить strict axes через config, а не hardcoded `_STRICT_AXIS_NAMES`.

Acceptance:

- `resolve_policy_for_subject("physics")` возвращает `natural_science v1.0`;
- `resolve_policy_for_subject("russian_language")` возвращает `language_native v1.0`;
- unknown subject все еще возвращает `base v1.0`.

### Фаза 6 - UI: выбор предмета и класса

Файлы:

- `apps/web/components/tasks/task-create-form.tsx`;
- `apps/web/lib/api-client.ts`;
- `apps/web/components/tasks/task-list.tsx`;
- `apps/web/app/library/page.tsx`;
- help demos.

Задачи:

- Заменить двухпунктовый select на каскад:
  1. класс;
  2. предмет;
  3. курс, если нужен.
- Ввести поиск по предметам.
- Разделить required/conditional/profile subjects визуально, но не перегружать форму.
- Показывать предупреждение для conditional subjects: "доступно при выборе школы/родителей/профиля".
- Обновить empty/error/loading states.

Acceptance:

- Учитель 6 класса видит биологию и географию, но не физику и химию.
- Учитель 8 класса видит физику, химию, ОБЗР.
- Учитель 4 класса видит ОРКСЭ.
- Учитель 10 класса видит индивидуальный проект.

### Фаза 7 - Evaluation: goldset matrix

Файлы:

- `docs/goldset/<subject>/*.yaml`;
- `docs/antipatterns/*.yaml`;
- `tests/goldset.py`;
- `scripts/regen_goldset.py`;
- `scripts/benchmark_pipeline.py`.

Задачи:

- Перестать обходить только `math` и `english`; читать subject catalog и находить fixtures по всем subject dirs.
- Ввести уровни eval:
  - `smoke`: по 1 fixture на каждый method_family;
  - `coverage`: 1-2 fixtures на каждый обязательный предмет;
  - `strict`: расширенный live GigaChat gate.
- Не требовать сразу 80% по всем новым предметам в blocking CI. Сначала сделать reporting gate, затем повышать до blocking.

Минимальный стартовый набор:

| Family | Fixtures |
|---|---:|
| math | 10 существующих + 3 старшая школа |
| language_foreign | 5 существующих + 2 второй иностранный |
| language_native | 5 русский язык |
| literature | 4 литературное чтение/литература |
| social_science | 6 история/обществознание/ДНКР/ОРКСЭ |
| natural_science | 8 окружающий мир/биология/география/физика/химия |
| informatics | 4 |
| arts | 4 |
| technology/safety/pe/project | 8 |

Acceptance:

- `pytest tests/goldset.py --subjects=smoke` проходит стабильно;
- отчет показывает pass rate по family и subject;
- новые failures видны как отдельная таблица, а не общий "goldset failed".

### Фаза 8 - Observability and rollout

Задачи:

- Логировать `subject_slug`, `grade_level`, `course_slug`, `method_family`, `policy_name`, `policy_version`.
- Добавить метрики:
  - generation success rate by subject;
  - repair rate by subject;
  - JSON validation failure by prompt version;
  - judge disagreement by family;
  - teacher manual edit rate by subject.
- Добавить feature flag:
  - `SUBJECT_CATALOG_ENABLED`;
  - `SUBJECTS_ALL_ENABLED`;
  - `SUBJECTS_REPORT_ONLY_GOLDSET`.
- Rollout:
  1. internal only;
  2. all subjects in UI but with label "экспериментально";
  3. production-quality badges only for validated subjects;
  4. remove experimental label per family when goldset stable.

## 10. Error & Rescue Registry

| Codepath | Что может пойти не так | Rescue action | Пользователь видит |
|---|---|---|---|
| `GET /subjects/catalog` | catalog YAML невалиден | fail startup или 500 с structured log | "Список предметов временно недоступен" |
| `POST /tasks` | subject не найден | 422 с allowed values | "Выберите предмет из списка" |
| `POST /tasks` | grade не подходит предмету | 422 с subject/grade detail | "Этот предмет не изучается в выбранном классе" |
| Analyzer v2 | LLM вернул legacy subject | adapter maps to slug или validation retry | обычный retry, затем 502 |
| Analyzer v2 | LLM вернул unknown для известного subject | force subject from task metadata, log mismatch | профиль построен, но с предупреждением в logs |
| Generator v2 | subject pack слишком большой | compact pack by family | генерация продолжается |
| Policy resolver | exact policy отсутствует | fallback family/base | trust strip показывает fallback |
| Goldset | новый предмет падает | report-only на раннем этапе | пользователю не видно, team видит отчет |
| UI catalog load | network fail | cached labels или retry | disable submit + понятный error |

Критический gap: нельзя молча мапить новый предмет в `unknown`. Это скрывает качество. Маппинг в base допустим только с сохранением реального `subject_slug` и видимым `policy_name=base`.

## 11. Failure Modes

| Failure mode | Риск | План защиты |
|---|---|---|
| UI показывает все предметы, но качество как у generic LLM | высокий | experimental badges, family goldset, metrics by subject |
| Нормативный список устаревает | средний | `catalog_version`, sources, отдельный ежегодный update task |
| Региональные языки раздувают scope | высокий | conditional category, не пытаться перечислить все языки как production-quality на первом этапе |
| Предметы с фактологией генерируют ложные факты | высокий | social_science/natural_science policies, invariant locks, "не менять факты" prompt, teacher warning |
| Физика/химия создают нерешаемые задачи | высокий | units/law invariants, answer_form checks, targeted fixtures |
| ОБЗР/технология/ФК создают опасные инструкции | высокий | safety policy, refusal/needs_review for unsafe transformations |
| Goldset становится слишком дорогим на live LLM | средний | smoke/reporting/strict tiers |
| Prompt JSON ломается от длинных subject packs | средний | compact subject pack schema, max token budget tests |

## 12. NOT in scope первого релиза

- Полное соответствие каждой теме ФРП по каждому классу.
- Автоматическое доказательство правильности ответов для физики/химии/информатики.
- Генерация заданий по всем родным языкам народов РФ на production-quality уровне.
- Проверка ученических ответов и выставление оценок.
- Банк заданий ОГЭ/ЕГЭ.
- Профильное расписание конкретной школы.
- Персонализация под конкретный УМК.

## 13. Implementation tasks

- [ ] T1 (P1, human: 1 day / CC: 1-2h) - Subject catalog - создать `apps/api/subjects/catalog.yaml`, loader, schemas, unit tests.
- [ ] T2 (P1, human: 1 day / CC: 1-2h) - Tasks API - добавить `grade_level`, `course_slug`, `subject_catalog_version`, валидировать subject по catalog.
- [ ] T3 (P1, human: 0.5 day / CC: 45min) - Web API types - убрать `Subject = "math" | "english"`, перейти на catalog-driven types.
- [ ] T4 (P1, human: 1 day / CC: 1-2h) - Task form - заменить select предмета на grade -> subject -> course selector.
- [ ] T5 (P1, human: 2 days / CC: 3-4h) - Analyzer v2 - добавить универсальный профиль и legacy adapter.
- [ ] T6 (P1, human: 1 day / CC: 1-2h) - Generator v2 - добавить subject pack и family-aware prompt rules.
- [ ] T7 (P1, human: 1 day / CC: 1-2h) - Policies - discovery by glob, selection exact -> family -> base.
- [ ] T8 (P2, human: 2 days / CC: 3-4h) - Family policies - создать базовые policies для 12 method families.
- [ ] T9 (P1, human: 2 days / CC: 3-4h) - Goldset smoke - добавить fixtures по каждому method family и reporting gate.
- [ ] T10 (P2, human: 1 day / CC: 1-2h) - Observability - метрики и logs по subject/grade/family.
- [ ] T11 (P2, human: 1 day / CC: 1-2h) - Docs/help - обновить README, help, PDF help, customer pages.
- [ ] T12 (P2, human: 1 day / CC: 1-2h) - Rollout flags - добавить feature flags для catalog/all subjects/report-only eval.

## 14. Рекомендуемый порядок PR

1. `feat(api): add 2026 Russian school subject catalog`
2. `feat(api): validate task subjects by catalog`
3. `feat(web): select grade and subject from catalog`
4. `feat(api): introduce analyzer profile v2`
5. `feat(api): pass subject packs to generator`
6. `feat(api): resolve policies by method family`
7. `test(eval): add all-subject smoke goldset`
8. `feat(obs): add subject-level generation metrics`
9. `docs: document all-subject support and rollout`

Не объединять все в один PR. Это будет слишком большой blast radius: API, prompts, schemas, tests, UI и docs одновременно.

## 15. Acceptance criteria

### Product

- Учитель может создать задание для любого обязательного предмета РФ 1-11 классов из каталога.
- Учитель выбирает класс до предмета, список предметов фильтруется по классу.
- Conditional/profile subjects видны, но помечены статусом.
- Для validated families trust strip показывает policy не хуже family-level.
- Для experimental subjects UI честно говорит, что качество в бета-режиме.

### Engineering

- Старые math/english flows не регрессируют.
- `pytest -m fast` проходит.
- Existing goldset math/english pass-rate не ниже текущего baseline.
- New smoke goldset проходит по всем method families.
- Prompt versions bumped.
- Policy versions bumped.
- No raw hardcoded subject lists outside catalog tests.

### Operations

- Можно увидеть success/repair/fail by subject.
- Можно отключить all-subject UI feature flag без rollback БД.
- Unknown/fallback policy не скрывается.

## 16. Dream state delta

```text
CURRENT
  TeacherFlow честно силен в math 5-9 и English A2-B1.
  Остальные предметы архитектурно возможны, но продуктово не включены.

THIS PLAN
  TeacherFlow получает subject platform:
  каталог 2026, классы, курсы, family policies, analyzer/generator v2,
  UI выбора предмета и отчетность качества по предметам.

12-MONTH IDEAL
  Учитель любого предмета создает раздатку за 5 минут.
  Сервис знает класс, предмет, тип задания, методическую policy,
  показывает уровень доверия и не обещает больше, чем проверено evals.
```

## 17. Самые важные продуктовые решения

1. Не скрывать экспериментальность новых предметов. Учителя простят "бета", но не простят уверенную плохую раздатку.
2. Предметы открывать через catalog, качество поднимать через family policies и evals.
3. Не делать отдельную policy для каждого предмета в первом PR. Это выглядит полно, но будет пустым качеством.
4. Родные языки и второй иностранный поддержать как conditional, но не заявлять production-quality без fixtures.
5. Для фактологических предметов важнее сохранение фактов и контекста, чем "уникальные ответы любой ценой".

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `plan-ceo-review` | Scope & strategy | 1 | DONE_WITH_CONCERNS | AskUserQuestion unavailable, workflow adapted to written plan |
| Codex Review | n/a | Independent 2nd opinion | 0 | not run | Not requested and no interactive gate available |
| Eng Review | n/a | Architecture & tests | 0 | required next | Needed before implementation |
| Design Review | n/a | UI/UX gaps | 0 | recommended later | UI subject selector changes need design review |
| DX Review | n/a | Developer experience gaps | 0 | not run | Not needed for planning output |

- UNRESOLVED: exact rollout appetite for beta subjects, exact number of fixtures per subject, whether to include regional native-language production packs in phase 1.
- VERDICT: CEO plan ready as implementation input. Run engineering review before coding because this touches API schemas, prompts, policies, tests, UI and rollout.
