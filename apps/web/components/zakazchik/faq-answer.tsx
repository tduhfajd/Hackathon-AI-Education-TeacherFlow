import Link from "next/link";
import type { ReactNode } from "react";

import {
  isPipelineFlowchartMarker,
  PipelineFlowchart,
} from "@/components/zakazchik/pipeline-flowchart";

const NUMBERED_LINE = /^\d+\.\s+/;
const BULLET_LINE = /^[-•*]\s+/;
const H3_LINE = /^###\s+(.+)$/;
const BOLD_SEGMENT = /(\*\*[^*]+\*\*)/g;
const MARKDOWN_LINK = /\[([^\]]+)\]\(([^)]+)\)/g;
const BARE_URL = /(https?:\/\/[^\s)]+)/g;

function splitBlocks(answer: string): string[] {
  return answer.split(/\n\n+/).map((b) => b.trim()).filter(Boolean);
}

function splitLines(block: string): string[] {
  return block
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

function isTableRow(line: string): boolean {
  const t = line.trim();
  return t.startsWith("|") && t.endsWith("|");
}

function parseTableRow(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isSeparatorRow(line: string): boolean {
  const cells = parseTableRow(line);
  return cells.length > 0 && cells.every((c) => /^:?-{3,}:?$/.test(c));
}

type ParsedTable = {
  header: string[];
  rows: string[][];
};

function parseMarkdownTable(lines: string[]): ParsedTable | null {
  if (lines.length < 2 || !lines.every(isTableRow)) {
    return null;
  }

  const parsed = lines.map(parseTableRow);
  if (lines.length >= 2 && isSeparatorRow(lines[1])) {
    return { header: parsed[0], rows: parsed.slice(2) };
  }
  return { header: [], rows: parsed };
}

function isInternalPath(href: string): boolean {
  return href.startsWith("/");
}

function formatTextWithLinks(text: string, keyPrefix: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  let lastIndex = 0;
  let partIndex = 0;

  const emitPlain = (plain: string) => {
    if (!plain) return;
    const boldParts = plain.split(BOLD_SEGMENT).filter((p) => p.length > 0);
    for (const part of boldParts) {
      const k = `${keyPrefix}-p-${partIndex++}`;
      if (part.startsWith("**") && part.endsWith("**")) {
        nodes.push(
          <strong key={k} className="font-medium text-foreground">
            {part.slice(2, -2)}
          </strong>,
        );
      } else {
        nodes.push(<span key={k}>{part}</span>);
      }
    }
  };

  const combined = new RegExp(
    `${MARKDOWN_LINK.source}|${BARE_URL.source}`,
    "g",
  );
  let match: RegExpExecArray | null;
  while ((match = combined.exec(text)) !== null) {
    emitPlain(text.slice(lastIndex, match.index));
    const k = `${keyPrefix}-l-${partIndex++}`;
    if (match[0].startsWith("[")) {
      const md = match[0].match(/\[([^\]]+)\]\(([^)]+)\)/);
      if (md) {
        const label = md[1];
        const href = md[2];
        if (isInternalPath(href)) {
          nodes.push(
            <Link
              key={k}
              href={href}
              className="font-medium text-primary underline hover:no-underline"
            >
              {label}
            </Link>,
          );
        } else {
          nodes.push(
            <a
              key={k}
              href={href}
              className="font-medium text-primary underline hover:no-underline"
              target="_blank"
              rel="noopener noreferrer"
            >
              {label}
            </a>,
          );
        }
      }
    } else {
      const href = match[0].replace(/[.,;:!?)]+$/, "");
      const trailing = match[0].slice(href.length);
      nodes.push(
        <a
          key={k}
          href={href}
          className="break-all font-medium text-primary underline hover:no-underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          {href}
        </a>,
      );
      if (trailing) emitPlain(trailing);
    }
    lastIndex = match.index + match[0].length;
  }
  emitPlain(text.slice(lastIndex));
  return nodes;
}

function formatInline(text: string, keyPrefix = "inline"): ReactNode {
  const parts = formatTextWithLinks(text, keyPrefix);
  if (parts.length === 1 && typeof parts[0] === "string") {
    return text;
  }
  return <>{parts}</>;
}

function MarkdownTable({
  table,
  keyPrefix,
}: {
  table: ParsedTable;
  keyPrefix: string;
}) {
  const colCount = Math.max(
    table.header.length,
    ...table.rows.map((r) => r.length),
    1,
  );

  return (
    <div className="my-4 overflow-x-auto rounded-lg border border-border">
      <table className="w-full min-w-[20rem] border-collapse text-sm">
        {table.header.length > 0 ? (
          <thead>
            <tr className="border-b border-border bg-muted/40">
              {table.header.map((cell, ci) => (
                <th
                  key={`${keyPrefix}-h-${ci}`}
                  className="px-3 py-2 text-left font-medium text-foreground"
                >
                  {formatInline(cell, `${keyPrefix}-h-${ci}`)}
                </th>
              ))}
              {table.header.length < colCount
                ? Array.from({ length: colCount - table.header.length }).map(
                    (_, ci) => (
                      <th key={`${keyPrefix}-hpad-${ci}`} className="px-3 py-2" />
                    ),
                  )
                : null}
            </tr>
          </thead>
        ) : null}
        <tbody>
          {table.rows.map((row, ri) => (
            <tr
              key={`${keyPrefix}-r-${ri}`}
              className="border-b border-border last:border-0 even:bg-muted/20"
            >
              {row.map((cell, ci) => (
                <td
                  key={`${keyPrefix}-r-${ri}-c-${ci}`}
                  className="px-3 py-2 align-top text-muted-foreground"
                >
                  {formatInline(cell, `${keyPrefix}-r-${ri}-c-${ci}`)}
                </td>
              ))}
              {row.length < colCount
                ? Array.from({ length: colCount - row.length }).map((_, ci) => (
                    <td key={`${keyPrefix}-r-${ri}-pad-${ci}`} className="px-3 py-2" />
                  ))
                : null}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function renderTextLines(lines: string[], blockIndex: number): ReactNode {
  if (lines.length === 0) return null;

  if (lines.every((line) => NUMBERED_LINE.test(line))) {
    return (
      <ol className="list-decimal space-y-2 pl-6 marker:text-foreground/80">
        {lines.map((line, lineIndex) => (
          <li key={lineIndex} className="pl-1">
            {formatInline(
              line.replace(NUMBERED_LINE, ""),
              `b${blockIndex}-n${lineIndex}`,
            )}
          </li>
        ))}
      </ol>
    );
  }

  if (lines.every((line) => BULLET_LINE.test(line))) {
    return (
      <ul className="list-disc space-y-2 pl-6 marker:text-foreground/80">
        {lines.map((line, lineIndex) => (
          <li key={lineIndex} className="pl-1">
            {formatInline(
              line.replace(BULLET_LINE, ""),
              `b${blockIndex}-u${lineIndex}`,
            )}
          </li>
        ))}
      </ul>
    );
  }

  return (
    <div className="space-y-3">
      {lines.map((line, lineIndex) => {
        const h3 = line.match(H3_LINE);
        if (h3) {
          return (
            <h3
              key={lineIndex}
              className="text-base font-semibold text-foreground"
            >
              {h3[1]}
            </h3>
          );
        }
        if (lines.length === 1) {
          return (
            <p key={lineIndex}>{formatInline(line, `b${blockIndex}`)}</p>
          );
        }
        return (
          <p key={lineIndex}>
            {formatInline(line, `b${blockIndex}-l${lineIndex}`)}
          </p>
        );
      })}
    </div>
  );
}

function renderBlock(block: string, blockIndex: number): ReactNode {
  if (isPipelineFlowchartMarker(block)) {
    return <PipelineFlowchart key={`b${blockIndex}-pipeline`} />;
  }

  const lines = splitLines(block);
  if (lines.length === 0) return null;

  if (lines.every(isTableRow)) {
    const table = parseMarkdownTable(lines);
    if (table) {
      return <MarkdownTable table={table} keyPrefix={`b${blockIndex}-t`} />;
    }
  }

  const segments: ReactNode[] = [];
  let i = 0;
  let segIndex = 0;

  while (i < lines.length) {
    if (isTableRow(lines[i])) {
      const tableLines: string[] = [];
      while (i < lines.length && isTableRow(lines[i])) {
        tableLines.push(lines[i]);
        i += 1;
      }
      const table = parseMarkdownTable(tableLines);
      if (table) {
        segments.push(
          <MarkdownTable
            key={`b${blockIndex}-s${segIndex++}`}
            table={table}
            keyPrefix={`b${blockIndex}-s${segIndex}`}
          />,
        );
      }
    } else {
      const textLines: string[] = [];
      while (i < lines.length && !isTableRow(lines[i])) {
        textLines.push(lines[i]);
        i += 1;
      }
      segments.push(
        <div key={`b${blockIndex}-s${segIndex++}`}>
          {renderTextLines(textLines, blockIndex * 100 + segIndex)}
        </div>,
      );
    }
  }

  if (segments.length === 1) return segments[0];
  return <div className="space-y-3">{segments}</div>;
}

type FaqAnswerProps = {
  answer: string;
};

/** Renders FAQ / article text with paragraphs, lists, tables, bold, and links. */
export function FaqAnswer({ answer }: FaqAnswerProps) {
  const blocks = splitBlocks(answer);

  if (blocks.length === 0) {
    return <p>{formatInline(answer)}</p>;
  }

  return (
    <>
      {blocks.map((block, blockIndex) => (
        <div key={blockIndex}>{renderBlock(block, blockIndex)}</div>
      ))}
    </>
  );
}
