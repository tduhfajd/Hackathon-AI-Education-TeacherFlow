/**
 * Client-side mirror of apps/api/exports/text_format.py for UI rendering.
 * Keep numbering / section heuristics in sync when changing either file.
 */

import {
  normalizeAnswerMath,
  normalizeCaretMathDelimiters,
} from "@/lib/math/normalize-caret-math";
import { renderMathInHtml } from "@/lib/math/render-math-in-html";

const NUMBERED = /^(\d+)[.)]\s+(.+)$/;
const SECTION =
  /^(?:часть\s+[a-zа-я0-9]+|part\s+[a-z0-9]+|exercise\s+[a-z0-9]+|задание\s+\d+|[A-ZА-Я]\.\s)/i;
const SECTION_HEADING = /^(?:часть|part|exercise|задание)/i;
/** Lowercase а)/б)/a)/b) sub-items and em-dash lines continue the previous task. */
const SUB_ITEM = /^(?:[а-яa-z][.)]\s|—\s)/;

export function normalizeWorksheetLineBreaks(text: string): string {
  if (!text) return text;
  let out = text.replace(/\r\n/g, "\n").replace(/\\r\\n/g, "\n").replace(/\\n/g, "\n");
  // Mirror API normalization: leaked LaTeX ``\\2)`` between tasks means a line break.
  out = out.replace(/\\\\(?=\s*\d+[.)]\s)/g, "\n");
  out = out.replace(/\\\n/g, "\n");
  return out;
}

function nextNonemptyLine(lines: string[], start: number): string | null {
  for (let i = start + 1; i < lines.length; i += 1) {
    const stripped = lines[i].trim();
    if (stripped) return stripped;
  }
  return null;
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Plain text → HTML for display when no stored rich-text column exists. */
export function formatPlainTextToHtml(text: string): string {
  const normalized = normalizeCaretMathDelimiters(
    normalizeWorksheetLineBreaks(text).trim()
  );
  if (!normalized) return "<p></p>";

  const lines = normalized.split("\n");
  const parts: string[] = [];
  const paragraph: string[] = [];
  let inList = false;
  let liOpen = false;
  let liNum = 0;
  let liLines: string[] = [];

  const flushParagraph = () => {
    if (!paragraph.length) return;
    const body = escapeHtml(paragraph.join("\n")).replace(/\n/g, "<br/>");
    parts.push(`<p>${body}</p>`);
    paragraph.length = 0;
  };

  const closeCurrentLi = () => {
    if (!liOpen) return;
    const body = liLines.map(escapeHtml).join("<br/>");
    parts.push(`<li value="${liNum}"><strong>${liNum})</strong> ${body}</li>`);
    liLines = [];
    liOpen = false;
  };

  const closeList = () => {
    closeCurrentLi();
    if (inList) {
      parts.push("</ol>");
      inList = false;
    }
  };

  for (let lineIdx = 0; lineIdx < lines.length; lineIdx += 1) {
    const stripped = lines[lineIdx].trim();
    if (!stripped) {
      if (inList && liOpen) {
        const nxt = nextNonemptyLine(lines, lineIdx);
        if (nxt && SUB_ITEM.test(nxt)) continue;
        closeCurrentLi();
        continue;
      }
      flushParagraph();
      closeList();
      continue;
    }

    const numbered = stripped.match(NUMBERED);
    if (numbered) {
      flushParagraph();
      if (!inList) {
        parts.push('<ol class="task-items">');
        inList = true;
      } else {
        closeCurrentLi();
      }
      liNum = Number.parseInt(numbered[1], 10);
      liLines = [numbered[2]];
      liOpen = true;
      continue;
    }

    if (SECTION.test(stripped)) {
      flushParagraph();
      closeList();
      const headingClass = SECTION_HEADING.test(stripped) ? "section-heading" : "";
      const cls = headingClass ? ` class="${headingClass}"` : "";
      parts.push(`<p${cls}><strong>${escapeHtml(stripped)}</strong></p>`);
      continue;
    }

    if (inList && liOpen) {
      liLines.push(stripped);
      continue;
    }

    closeList();
    paragraph.push(stripped);
  }

  flushParagraph();
  closeList();

  return parts.length ? parts.join("\n") : `<p>${escapeHtml(normalized)}</p>`;
}

/**
 * Read-only worksheet body (cards, эталон, present).
 * Matches PDF/share export: format plain text, not editor HTML blobs where
 * each line became its own `<ol><li>…</li></ol>` (every marker shows "1.").
 */
export function worksheetDisplayHtml(plain: string): string {
  return formatPlainTextToHtml(plain);
}

/** Эталон / task reference: prefer saved TipTap HTML (same as variant cards). */
export function referenceBodyDisplayHtml(
  plain: string,
  originalTextHtml?: string | null
): string {
  if (originalTextHtml?.trim()) {
    return originalTextHtml;
  }
  return worksheetDisplayHtml(plain);
}

/** Variant card / present: prefer stored TipTap HTML (keeps editor math). */
export function variantBodyDisplayHtml(
  plain: string,
  contentHtml?: string | null
): string {
  if (contentHtml?.trim()) {
    return contentHtml;
  }
  return worksheetDisplayHtml(plain);
}

/** Single diff line: escape + KaTeX (comparison view, no block layout). */
export function plainLineDisplayHtml(line: string): string {
  const norm = normalizeCaretMathDelimiters(line);
  return renderMathInHtml(escapeHtml(norm));
}

/** KaTeX-ready HTML for the answer line on variant cards. */
export function variantAnswerDisplayHtml(answer: string): string {
  const norm = normalizeAnswerMath(answer.trim());
  const escaped = escapeHtml(norm);
  return `<p class="variant-answer">${renderMathInHtml(escaped)}</p>`;
}
