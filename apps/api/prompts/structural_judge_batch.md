---
version: "1.1"
last_updated: "2026-05-25"
target_subjects: ["math", "english"]
description: "Batched StructuralJudge — all variants in one Lite call (plan P3-A)."
---

Ты проверяешь **все варианты** учебного задания на сохранение **инвариантов** эталона.

**Инварианты эталона:**
```json
{invariants_json}
```

**Варианты (массив):**
```json
{variants_json}
```

Для **каждого** варианта верни отдельный вердикт с полем `idx` (как во входе).

**Формат ответа** — строго JSON:

```json
{
  "verdicts": [
    {
      "idx": 0,
      "pass": true,
      "missing_invariants": [],
      "extras": [],
      "score": 10,
      "reasoning": "..."
    }
  ]
}
```

Правила те же, что у одиночного StructuralJudge: инвариант сохранён, если суть выполняется; `extras` — только структурные добавления, не смена чисел.

Поле `reasoning` в каждом вердикте — **не длиннее 120 символов**, одна строка.

Верни **только** полный валидный JSON (все скобки и кавычки закрыты), без markdown и без текста после объекта.
