#!/usr/bin/env node
/**
 * Render LaTeX in HTML for PDF export (stdin → stdout).
 * - TipTap: span[data-type="inline-math"|"block-math"] data-latex="..."
 * - Delimiters: $...$ inline, $$...$$ display (text between tags only)
 */
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);

function loadKatex() {
  const bases = [
    join(here, "katex-assets", "node_modules", "katex"),
    join(here, "..", "apps", "web", "node_modules", "katex"),
  ];
  for (const base of bases) {
    try {
      return require(base);
    } catch {
      /* next */
    }
  }
  throw new Error(
    "katex not found: npm install in scripts/katex-assets or apps/web",
  );
}

const katex = loadKatex();

const TIPTAP_SPAN =
  /<span\b[^>]*data-type=["'](inline-math|block-math)["'][^>]*>[\s\S]*?<\/span>/gi;

const TAG_SPLIT = /(<[^>]+>)/g;
const BLOCK_MATH = /\$\$([\s\S]+?)\$\$/g;
const INLINE_MATH = /(?<!\$)\$(?!\$)((?:\\.|[^$\\])+?)\$(?!\$)/g;

function renderLatex(latex, displayMode) {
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

function replaceTipTapMath(html) {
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

function replaceDelimitersInText(text) {
  let s = text;
  s = s.replace(BLOCK_MATH, (_, latex) => {
    const t = latex.trim();
    return t ? `<div class="math-block">${renderLatex(t, true)}</div>` : _;
  });
  s = s.replace(INLINE_MATH, (_, latex) => {
    const t = latex.trim();
    return t ? `<span class="math-inline">${renderLatex(t, false)}</span>` : _;
  });
  return s;
}

function replaceDelimiterMath(html) {
  const parts = html.split(TAG_SPLIT);
  for (let i = 0; i < parts.length; i++) {
    if (parts[i].startsWith("<")) continue;
    parts[i] = replaceDelimitersInText(parts[i]);
  }
  return parts.join("");
}

function renderMathInHtml(html) {
  if (!html?.trim()) return html ?? "";
  let out = replaceTipTapMath(html);
  out = replaceDelimiterMath(out);
  return out;
}

writeFileSync(1, renderMathInHtml(readFileSync(0, "utf8")));
