---
version: "1.0"
last_updated: "2026-05-22"
target_subjects: ["math", "english"]
description: "Lite fallback — per-variant difficulty snapshots when generator omitted profile (plan P2-C)."
---

Ты оцениваешь **профиль сложности** для каждого варианта учебного задания — так же, как analyzer, но без `subject` и `invariants`.

**Эталонный профиль (оригинал):**
```json
{reference_profile_json}
```

**Варианты (только текст и ответ):**
```json
{variants_json}
```

Для каждого варианта оцени фактическую сложность его `text`/`answer` относительно эталона. Не копируй эталон слепо — отрази реальные шаги, операции, Bloom, форму ответа.

**Формат ответа** — строго JSON:

```json
{
  "profiles": [
    {
      "idx": 0,
      "profile": {
        "steps": 2,
        "operations": ["умножение"],
        "bloom_level": "apply",
        "lexical_complexity": "A2",
        "answer_form": "число",
        "numeric_range_class": "int_0_100",
        "solution_uniqueness": "unique",
        "cefr_level": null,
        "grammar_targets": null
      }
    }
  ]
}
```

- `idx` должен совпадать с входным вариантом.
- Для math заполняй `numeric_range_class`, `solution_uniqueness`; для english — `cefr_level`, `grammar_targets`.
- Неиспользуемые поля — `null`.

Верни **только** валидный JSON, без markdown-обёрток.
