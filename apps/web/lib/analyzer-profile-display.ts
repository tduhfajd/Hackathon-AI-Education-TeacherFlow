/** Russian labels for AnalyzerOutput fields shown in the reference analysis panel. */

export type AnalyzerProfile = {
  subject?: string;
  steps?: number;
  operations?: string[];
  bloom_level?: string;
  lexical_complexity?: string;
  answer_form?: string;
  invariants?: string[];
  numeric_range_class?: string | null;
  solution_uniqueness?: string | null;
  cefr_level?: string | null;
  grammar_targets?: string[] | null;
};

const SUBJECT_LABELS: Record<string, string> = {
  math: "Математика",
  english: "Английский язык",
  unknown: "Не определён",
};

const ANSWER_FORM_LABELS: Record<string, string> = {
  число: "Задача с числовым ответом",
  выражение: "Задача с выражением",
  список: "Задание со списком ответов",
  текст: "Задание с развёрнутым ответом",
  выбор: "Задание с выбором ответа",
};

const BLOOM_LABELS: Record<string, string> = {
  remember: "Вспоминание",
  understand: "Понимание",
  apply: "Применение",
  analyze: "Анализ",
  evaluate: "Оценка",
  create: "Создание",
};

/** CEFR codes from analyzer — for math show Russian labels, not «лексика B1». */
const MATH_TEXT_COMPLEXITY_LABELS: Record<string, string> = {
  A1: "простые формулировки",
  A2: "стандартные школьные формулировки",
  B1: "стандартные школьные формулировки",
  B2: "развёрнутые формулировки",
  C1: "формулировки повышенной сложности",
};

const NUMERIC_RANGE_LABELS: Record<string, string> = {
  int_0_10: "Целые числа 0–10",
  int_0_100: "Целые числа 0–100",
  int_100_1000: "Целые числа 100–1000",
  fractions: "Дроби",
  decimals: "Десятичные",
  negative: "Отрицательные числа",
  mixed: "Смешанные числа",
};

export function subjectLabel(
  subject: string | undefined,
  labels?: Record<string, string>
): string {
  if (!subject) return "—";
  if (labels?.[subject]) return labels[subject];
  return SUBJECT_LABELS[subject] ?? subject;
}

export function taskTypeLabel(profile: AnalyzerProfile): string {
  const form = profile.answer_form;
  if (form && ANSWER_FORM_LABELS[form]) {
    return ANSWER_FORM_LABELS[form];
  }
  const bloom = profile.bloom_level;
  if (bloom && BLOOM_LABELS[bloom]) {
    return `Уровень Блума: ${BLOOM_LABELS[bloom]}`;
  }
  return "Учебное задание";
}

/** Elements the generator may change (from operations + subject hints). */
export function variableElements(profile: AnalyzerProfile): string[] {
  const out: string[] = [];
  if (profile.operations?.length) {
    for (const op of profile.operations) {
      out.push(op);
    }
  }
  if (profile.numeric_range_class) {
    const label = NUMERIC_RANGE_LABELS[profile.numeric_range_class];
    if (label && !out.some((x) => x.includes("числ"))) {
      out.push(`Числовые данные (${label})`);
    }
  }
  if (profile.grammar_targets?.length) {
    for (const g of profile.grammar_targets) {
      out.push(`Грамматика: ${g}`);
    }
  }
  if (profile.subject === "english" && profile.cefr_level) {
    out.push(`Лексика и формулировки (CEFR ${profile.cefr_level})`);
  }
  if (out.length === 0) {
    out.push("Числа, формулировки и контекст — по выбранным стратегиям вариации");
  }
  return out;
}

export function invariantElements(profile: AnalyzerProfile): string[] {
  return profile.invariants?.length ? [...profile.invariants] : ["Не выделены — проверка структуры ослаблена"];
}

export function difficultySummary(profile: AnalyzerProfile): string {
  const parts: string[] = [];
  if (profile.steps != null) {
    parts.push(`${profile.steps} шаг(ов) решения`);
  }
  if (profile.bloom_level) {
    parts.push(BLOOM_LABELS[profile.bloom_level] ?? profile.bloom_level);
  }
  if (profile.lexical_complexity) {
    if (profile.subject === "math") {
      parts.push(
        MATH_TEXT_COMPLEXITY_LABELS[profile.lexical_complexity] ??
          `сложность формулировки (${profile.lexical_complexity})`
      );
    } else if (profile.subject === "english") {
      parts.push(`лексика ${profile.lexical_complexity}`);
    } else {
      parts.push(`сложность текста ${profile.lexical_complexity}`);
    }
  }
  if (profile.subject === "english" && profile.cefr_level) {
    parts.push(`CEFR ${profile.cefr_level}`);
  }
  if (profile.numeric_range_class) {
    parts.push(NUMERIC_RANGE_LABELS[profile.numeric_range_class] ?? profile.numeric_range_class);
  }
  return parts.length ? parts.join(" · ") : "Профиль сложности построен";
}
