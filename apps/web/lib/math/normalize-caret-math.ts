/**
 * Mirror of apps/api/exports/math_delimiters.py — keep regex behavior in sync.
 */

const POLY_EQ =
  /(?<!\$)(\d*\s*[a-zA-Z](?:\s*\^\s*\{?\d+\}?|\^{?\d+})?(?:\s*[-+−]\s*(?:\d+\s*[a-zA-Z](?:\s*\^\s*\{?\d+\}?)?|\d+))*\s*=\s*-?\d+(?:\.\d+)?)(?!\$)/g;

const DISCRIMINANT = /(?<!\$)(D\s*=\s*b\s*\^?\{?2\}?\s*[-+−]\s*4\s*ac)(?!\$)/gi;

function wrapInline(body: string): string {
  const s = body.trim();
  if (s.startsWith("$") && s.endsWith("$")) return s;
  return `$${s}$`;
}

/** JSON \\f in "\\frac" becomes form feed — show as ☒rac in the UI without this. */
const JSON_LATEX_REPAIRS: [string, string][] = [
  ["\u000crac", "\\frac"],
  ["\u0009imes", "\\times"],
  ["\u0009heta", "\\theta"],
  ["\u0009ext{", "\\text{"],
  ["\u0008eta", "\\beta"],
  ["\u0008egin{", "\\begin"],
  ["\u000aeq", "\\neq"],
];

const BARE_LATEX_INLINE =
  /(?<!\$)(\\(?:frac|dfrac|tfrac)\{[^{}]+\}\{[^{}]+\}|\\sqrt\{[^{}]+\}|\\(?:times|cdot|div|pm|mp|leq|geq|neq))(?!\$)/g;

const VARIABLE_PM_ANSWER =
  /(?<!\$)([a-zA-Z](?:_\{?[^{}]+\}?)?\s*=\s*\\pm\s*-?\d+(?:\.\d+)?)(?!\$)/g;

function repairJsonLatexEscapes(text: string): string {
  let out = text;
  for (const [broken, fixed] of JSON_LATEX_REPAIRS) {
    out = out.split(broken).join(fixed);
  }
  return out;
}

function wrapBareLatexExpressions(text: string): string {
  return text.replace(BARE_LATEX_INLINE, (cmd) => `$${cmd}$`);
}

/** Colon/semicolon glued to $…$ → insert space (LLM / PDF parity with API). */
function ensureSpaceBeforeInlineMath(text: string): string {
  return text.replace(/([:;,])(\$)/g, "$1 $2");
}

/** Bare x^2 … = 0 and bare \\frac → $...$ for KaTeX in HtmlContentView. */
export function normalizeCaretMathDelimiters(text: string): string {
  if (!text.trim()) return text;
  let out = repairJsonLatexEscapes(text);
  out = out.replace(POLY_EQ, (_, eq) => wrapInline(eq));
  out = out.replace(DISCRIMINANT, (_, eq) => wrapInline(eq));
  out = wrapBareLatexExpressions(out);
  return ensureSpaceBeforeInlineMath(out);
}

/** Variant answer line — mirror apps/api/exports/math_delimiters.normalize_answer_math */
export function normalizeAnswerMath(text: string): string {
  const trimmed = text.trim();
  if (!trimmed) return text;
  let out = repairJsonLatexEscapes(trimmed);
  out = out.replace(VARIABLE_PM_ANSWER, (_, eq) => wrapInline(eq));
  if (!out.includes("$")) {
    out = wrapBareLatexExpressions(out);
  }
  if (out.includes("\\") && !out.includes("$")) {
    return `$${out}$`;
  }
  return out;
}
