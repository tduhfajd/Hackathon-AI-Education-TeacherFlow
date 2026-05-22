---
version: "1.0"
last_updated: "2026-05-22"
target_subjects: ["math", "english"]
description: "Batched DifficultyJudge — all variants in one Lite call (plan P3-A)."
---

Сравни **каждый** сгенерированный вариант с эталоном по когнитивной сложности.

**Эталонное задание:**
```
{reference_text}
```

**Профиль сложности эталона:**
```json
{reference_profile_json}
```

**Пороги политики:**
```
{policy_summary}
```

**Варианты (массив):**
```json
{variants_json}
```

Для **каждого** варианта оцени `delta_estimate` (−3…+3) и `pass` (true если |delta| ≤ 1).

**Формат ответа** — строго JSON:

```json
{
  "verdicts": [
    {
      "idx": 0,
      "delta_estimate": 0,
      "pass": true,
      "score": 10,
      "reasoning": "..."
    }
  ]
}
```

Верни **только** валидный JSON, без markdown-обёрток.
