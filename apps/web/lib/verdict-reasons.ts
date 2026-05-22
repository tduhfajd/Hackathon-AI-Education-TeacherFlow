/**
 * Turn stored judge/profile reason strings into plain Russian for teachers.
 * New generations already emit teacher text from the API; this covers older rows.
 */

const PREFIX_RE = /^(structural|difficulty|semantic|profile):\s*/i;

function stripPrefix(raw: string): string {
  return raw.replace(PREFIX_RE, "").trim();
}

function parseBracketList(inner: string): string {
  return inner
    .replace(/^\[|\]$/g, "")
    .split(",")
    .map((s) => s.trim().replace(/^['"]|['"]$/g, ""))
    .filter(Boolean)
    .join(", ");
}

/** Humanize one reason line for the «Подробнее о вердиктах» list. */
export function humanizeVerdictReason(raw: string): string {
  const body = stripPrefix(raw);
  if (!body) return raw;

  const ops = body.match(
    /operations symmetric_delta=\d+ \(ref=\[(.*?)\], var=\[(.*?)\]/,
  );
  if (ops) {
    return `Типы учебных действий разошлись: в эталоне — ${parseBracketList(ops[1])}; в варианте — ${parseBracketList(ops[2])}.`;
  }

  const cefr = body.match(/cefr_level mismatch \(ref=([^,]+), var=([^)]+)\)/);
  if (cefr) {
    return `Уровень языка (CEFR): в эталоне ${cefr[1].trim()}, в варианте ${cefr[2].trim()}.`;
  }

  const grammarExtra = body.match(/grammar_targets extra in variant: (\[.*\])/);
  if (grammarExtra) {
    return `В варианте появились лишние грамматические темы: ${parseBracketList(grammarExtra[1])}.`;
  }

  const bloom = body.match(
    /bloom_level delta=\d+ \(ref=([^,]+), var=([^,]+)/,
  );
  if (bloom) {
    return `Уровень мышления (Bloom): в эталоне «${bloom[1].trim()}», в варианте «${bloom[2].trim()}».`;
  }

  const steps = body.match(/steps delta=(\d+) \(ref=(\d+), var=(\d+)/);
  if (steps) {
    return `Число шагов решения: в эталоне ${steps[2]}, в варианте ${steps[3]}.`;
  }

  const difficulty = body.match(/difficulty: delta=(-?\d+)\s*[—-]\s*(.*)/i);
  if (difficulty) {
    const d = Number(difficulty[1]);
    const rest = difficulty[2].trim();
    const hint =
      d > 0
        ? `вариант сложнее эталона (+${d})`
        : d < 0
          ? `вариант проще эталона (${d})`
          : "сложность на грани допуска";
    return rest ? `Сложность: ${hint}. ${rest}` : `Сложность: ${hint}.`;
  }

  if (body.startsWith("structural:")) {
    return humanizeVerdictReason(`structural: ${body.slice("structural:".length)}`);
  }

  if (!/symmetric_delta|ref=|var=|delta=/.test(body)) {
    if (/^(Структура|Сложность|Уникальность):/.test(body)) {
      return body;
    }
    if (body.startsWith("Есть ") || body.startsWith("Найден")) {
      return `Уникальность: ${body}`;
    }
  }

  return body;
}

export function humanizeVerdictReasons(reasons: string[]): string[] {
  return reasons.map(humanizeVerdictReason).filter((r) => r.length > 0);
}
