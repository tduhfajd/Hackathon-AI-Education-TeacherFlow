import katex from "katex";

const TIPTAP_SPAN =
  /<span\b[^>]*data-type=["'](inline-math|block-math)["'][^>]*>[\s\S]*?<\/span>/gi;

const TAG_SPLIT = /(<[^>]+>)/g;
const BLOCK_MATH = /\$\$([\s\S]+?)\$\$/g;
const INLINE_MATH = /(?<!\$)\$(?!\$)((?:\\.|[^$\\])+?)\$(?!\$)/g;

function renderLatex(latex: string, displayMode: boolean): string {
  try {
    return katex.renderToString(latex, {
      displayMode,
      throwOnError: false,
      strict: "ignore",
      trust: false,
      output: "html",
    });
  } catch {
    const esc = latex.replace(/&/g, "&amp;").replace(/</g, "&lt;");
    return `<span class="formula">${esc}</span>`;
  }
}

function replaceTipTapMath(html: string): string {
  return html.replace(TIPTAP_SPAN, (full) => {
    const type = /data-type=["'](inline-math|block-math)["']/i.exec(full)?.[1];
    const latex = /data-latex=["']([^"']*)["']/i.exec(full)?.[1];
    if (!latex) return full;
    const display = type === "block-math";
    const rendered = renderLatex(latex, display);
    return display
      ? `<div class="math-block">${rendered}</div>`
      : `<span class="math-inline">${rendered}</span>`;
  });
}

function replaceDelimitersInText(text: string): string {
  let s = text;
  s = s.replace(BLOCK_MATH, (_, latex: string) => {
    const t = latex.trim();
    return t ? `<div class="math-block">${renderLatex(t, true)}</div>` : _;
  });
  s = s.replace(INLINE_MATH, (_, latex: string) => {
    const t = latex.trim();
    return t ? `<span class="math-inline">${renderLatex(t, false)}</span>` : _;
  });
  return s;
}

function replaceDelimiterMath(html: string): string {
  const parts = html.split(TAG_SPLIT);
  for (let i = 0; i < parts.length; i++) {
    if (parts[i].startsWith("<")) continue;
    parts[i] = replaceDelimitersInText(parts[i]);
  }
  return parts.join("");
}

/** Same rules as API PDF path (scripts/katex_html.mjs). */
export function renderMathInHtml(html: string): string {
  if (!html?.trim()) return html ?? "";
  let out = replaceTipTapMath(html);
  out = replaceDelimiterMath(out);
  return out;
}
