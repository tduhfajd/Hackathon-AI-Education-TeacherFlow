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
  ["\u000dight", "\\right"],
  ["\u0008eta", "\\beta"],
  ["\u0008egin{", "\\begin"],
  ["\u000aeq", "\\neq"],
];

const BARE_LATEX_INLINE =
  /(?<!\$)(\\(?:frac|dfrac|tfrac)\{[^{}]+\}\{[^{}]+\}|\\sqrt\{[^{}]+\}|\\(?:times|cdot|div|pm|mp|leq|geq|neq))(?!\$)/g;

const LEFT_RIGHT_INLINE =
  /(?<!\$)(\\left(?:\\\(|\\\)|\\\[|\\\]|\\\{|\\\}|\\\||[()\[\]{}|.])[\s\S]*?\\right(?:\\\(|\\\)|\\\[|\\\]|\\\{|\\\}|\\\||[()\[\]{}|.]))(?!\$)/g;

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
  let out = text.replace(LEFT_RIGHT_INLINE, (expr) => `$${expr}$`);
  out = mapOutsideMathDelimiters(out, (segment) =>
    segment.replace(BARE_LATEX_INLINE, (cmd) => `$${cmd}$`),
  );
  return out;
}

const BLOCK_MATH_RE = /\$\$([\s\S]+?)\$\$/g;
const INLINE_MATH_RE = /(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)/g;

/** Apply transform only outside existing $…$ / $$…$$ (avoids nested $ around \\frac). */
function mapOutsideMathDelimiters(
  text: string,
  transform: (segment: string) => string
): string {
  if (!text.includes("$")) return transform(text);

  const out: string[] = [];
  let pos = 0;
  let blockMatch: RegExpExecArray | null;
  BLOCK_MATH_RE.lastIndex = 0;
  while ((blockMatch = BLOCK_MATH_RE.exec(text)) !== null) {
    out.push(transform(text.slice(pos, blockMatch.index)));
    out.push(blockMatch[0]);
    pos = blockMatch.index + blockMatch[0].length;
  }

  const tail = text.slice(pos);
  let inlinePos = 0;
  let inlineMatch: RegExpExecArray | null;
  INLINE_MATH_RE.lastIndex = 0;
  while ((inlineMatch = INLINE_MATH_RE.exec(tail)) !== null) {
    out.push(transform(tail.slice(inlinePos, inlineMatch.index)));
    out.push(inlineMatch[0]);
    inlinePos = inlineMatch.index + inlineMatch[0].length;
  }
  out.push(transform(tail.slice(inlinePos)));
  return out.join("");
}

function normalizeMathOutsideDelimiters(segment: string): string {
  let out = segment.replace(POLY_EQ, (_, eq: string) => wrapInline(eq));
  out = out.replace(DISCRIMINANT, (_, eq: string) => wrapInline(eq));
  return wrapBareLatexExpressions(out);
}

/** Colon/semicolon glued to $…$ → insert space (LLM / PDF parity with API). */
function ensureSpaceBeforeInlineMath(text: string): string {
  return text.replace(/([:;,])(\$)/g, "$1 $2");
}

/** Bare x^2 … = 0 and bare \\frac → $...$ for KaTeX in HtmlContentView. */
export function normalizeCaretMathDelimiters(text: string): string {
  if (!text.trim()) return text;
  const repaired = repairJsonLatexEscapes(text);
  const out = mapOutsideMathDelimiters(repaired, normalizeMathOutsideDelimiters);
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
