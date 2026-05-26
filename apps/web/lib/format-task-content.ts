/**
 * Client-side mirror of apps/api/exports/text_format.py for UI rendering.
 * Keep numbering / section heuristics in sync when changing either file.
 */

import {
  normalizeAnswerMath,
  normalizeCaretMathDelimiters,
} from "@/lib/math/normalize-caret-math";
import { renderMathInHtml } from "@/lib/math/render-math-in-html";

export type NumberedTaskItem = { number: number; text: string };

export type TaskContentBlock =
  | { kind: "paragraph"; lines: string[] }
  | { kind: "section"; text: string }
  | { kind: "items"; items: NumberedTaskItem[] };

const NUMBERED = /^(\d+)[.)]\s+(.+)$/;
const SECTION =
  /^(?:часть\s+[a-zа-я0-9]+|part\s+[a-z0-9]+|exercise\s+[a-z0-9]+|задание\s+\d+)/i;

export function parseTaskContent(text: string): TaskContentBlock[] {
  const normalized = text.replace(/\r\n/g, "\n").trim();
  if (!normalized) return [];

  const blocks: TaskContentBlock[] = [];
  let paragraph: string[] = [];
  let items: NumberedTaskItem[] = [];

  const flushParagraph = () => {
    if (paragraph.length) {
      blocks.push({ kind: "paragraph", lines: [...paragraph] });
      paragraph = [];
    }
  };

  const flushItems = () => {
    if (items.length) {
      blocks.push({ kind: "items", items: [...items] });
      items = [];
    }
  };

  for (const raw of normalized.split("\n")) {
    const stripped = raw.trim();
    if (!stripped) {
      flushParagraph();
      flushItems();
      continue;
    }

    const numbered = stripped.match(NUMBERED);
    if (numbered) {
      flushParagraph();
      items.push({ number: Number.parseInt(numbered[1], 10), text: numbered[2] });
      continue;
    }

    if (SECTION.test(stripped)) {
      flushParagraph();
      flushItems();
      blocks.push({ kind: "section", text: stripped });
      continue;
    }

    flushItems();
    paragraph.push(stripped);
  }

  flushParagraph();
  flushItems();
  return blocks;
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
  const blocks = parseTaskContent(normalizeCaretMathDelimiters(text));
  if (!blocks.length) return "<p></p>";

  const parts: string[] = [];
  for (const block of blocks) {
    if (block.kind === "section") {
      parts.push(
        `<p class="section-heading"><strong>${escapeHtml(block.text)}</strong></p>`
      );
    } else if (block.kind === "items") {
      parts.push(
        '<ol class="task-items">' +
          block.items
            .map(
              (it) =>
                `<li value="${it.number}"><strong>${it.number})</strong> ${escapeHtml(it.text)}</li>`
            )
            .join("") +
          "</ol>"
      );
    } else {
      const body = escapeHtml(block.lines.join("\n")).replace(/\n/g, "<br/>");
      parts.push(`<p>${body}</p>`);
    }
  }
  return parts.join("\n");
}

/**
 * Read-only worksheet body (cards, эталон, present).
 * Matches PDF/share export: format plain text, not editor HTML blobs where
 * each line became its own `<ol><li>…</li></ol>` (every marker shows "1.").
 */
export function worksheetDisplayHtml(plain: string): string {
  return formatPlainTextToHtml(plain);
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

/** KaTeX-ready HTML for the answer line on variant cards. */
export function variantAnswerDisplayHtml(answer: string): string {
  const norm = normalizeAnswerMath(answer.trim());
  const escaped = escapeHtml(norm);
  return `<p class="variant-answer">${renderMathInHtml(escaped)}</p>`;
}
