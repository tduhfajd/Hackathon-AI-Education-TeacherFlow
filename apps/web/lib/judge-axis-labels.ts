/**
 * Plain-language explanations for the three judge axes (REVIEW-2026-05-21
 * §6.2 P1-2). The short axis labels in the variant card stay technical and
 * recognizable («Структура», «Сложность», «Уникальность») — that's the
 * vocabulary the methodology doc uses. The long form lives here, surfaced
 * via tooltips so a teacher (and a judge watching the screencast) sees
 * *what each axis actually checks* and *what to do when it's red*.
 *
 * Source of truth for axis semantics: docs/difficulty-methodology.md.
 */

export type JudgeAxis = "structural" | "difficulty" | "semantic";

interface AxisCopy {
  /** Short, neutral one-liner — what the axis is. */
  what: string;
  /** What "pass" means in concrete teacher terms. */
  passMeans: string;
  /** What to do if it's red. */
  ifRed: string;
}

const AXIS_COPY: Record<JudgeAxis, AxisCopy> = {
  structural: {
    what:
      "Структура: проверяет, что в варианте есть всё то же, что и в эталоне — формулировка, единицы измерения, требуемый ответ.",
    passMeans:
      "Все обязательные элементы задачи на месте, формат ответа совпадает с эталоном.",
    ifRed:
      "Скорее всего пропущено условие или единицы. Перегенерируйте — судьи передадут модели, чего не хватает.",
  },
  difficulty: {
    what:
      "Сложность: насколько вариант ближе или дальше от эталона по 5 осям профиля (числа, шаги, операции, формат, контекст).",
    passMeans:
      "Расчётный сдвиг по всем осям укладывается в допуск ±1 — ученик решит за то же время, что и эталон.",
    ifRed:
      "Вариант проще или сложнее эталона. Targeted repair (P1-6) принесёт исправление именно по той оси, что ушла.",
  },
  semantic: {
    what:
      "Уникальность: насколько вариант отличается от эталона и от других вариантов в наборе — не парафраз, не ответ-дубль.",
    passMeans:
      "Нет пар-двойников, ответы у вариантов разные, формулировка не копия эталона.",
    ifRed:
      "Найдены дубли или совпадение ответов. Перегенерируйте конкретный вариант.",
  },
};

/**
 * Build a multi-line tooltip for a judge badge: what the axis means,
 * what the model said about *this* variant, and what to do if it's red.
 */
export function formatAxisTooltip(
  axis: JudgeAxis,
  pass: boolean,
  modelReasoning: string,
): string {
  const copy = AXIS_COPY[axis];
  const lines = [
    copy.what,
    "",
    pass ? `✓ ${copy.passMeans}` : `✗ ${copy.ifRed}`,
  ];
  if (modelReasoning?.trim()) {
    lines.push("", `Судья сказал: ${modelReasoning}`);
  }
  return lines.join("\n");
}
