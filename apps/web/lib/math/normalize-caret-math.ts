/**
 * Mirror of apps/api/exports/math_delimiters.py — keep regex behavior in sync.
 */

const POLY_EQ =
  /(?<!\$)(\d*\s*[xX](?:\s*\^\s*\{?\d+\}?|\^{?\d+})?(?:\s*[-+−]\s*(?:\d+\s*[xX](?:\s*\^\s*\{?\d+\}?)?|\d+))*\s*=\s*0)(?!\$)/g;

const DISCRIMINANT = /(?<!\$)(D\s*=\s*b\s*\^?\{?2\}?\s*[-+−]\s*4\s*ac)(?!\$)/gi;

function wrapInline(body: string): string {
  const s = body.trim();
  if (s.startsWith("$") && s.endsWith("$")) return s;
  return `$${s}$`;
}

/** Bare x^2 … = 0 → $...$ for KaTeX in HtmlContentView. */
export function normalizeCaretMathDelimiters(text: string): string {
  if (!text.trim()) return text;
  let out = text.replace(POLY_EQ, (_, eq) => wrapInline(eq));
  out = out.replace(DISCRIMINANT, (_, eq) => wrapInline(eq));
  return out;
}
