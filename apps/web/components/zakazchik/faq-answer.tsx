import Link from "next/link";
import type { ReactNode } from "react";

const NUMBERED_LINE = /^\d+\.\s+/;
const BULLET_LINE = /^[-•*]\s+/;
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
          className="font-medium text-primary underline hover:no-underline break-all"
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

type FaqAnswerProps = {
  answer: string;
};

/** Renders FAQ / article text with paragraphs, lists, bold, and links. */
export function FaqAnswer({ answer }: FaqAnswerProps) {
  const blocks = splitBlocks(answer);

  if (blocks.length === 0) {
    return <p>{formatInline(answer)}</p>;
  }

  return (
    <>
      {blocks.map((block, blockIndex) => {
        const lines = splitLines(block);

        if (lines.length === 0) {
          return null;
        }

        if (lines.every((line) => NUMBERED_LINE.test(line))) {
          return (
            <ol
              key={blockIndex}
              className="list-decimal space-y-2 pl-6 marker:text-foreground/80"
            >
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
            <ul
              key={blockIndex}
              className="list-disc space-y-2 pl-6 marker:text-foreground/80"
            >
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

        if (lines.length === 1) {
          return <p key={blockIndex}>{formatInline(lines[0], `b${blockIndex}`)}</p>;
        }

        return (
          <div key={blockIndex} className="space-y-2">
            {lines.map((line, lineIndex) => (
              <p key={lineIndex}>{formatInline(line, `b${blockIndex}-l${lineIndex}`)}</p>
            ))}
          </div>
        );
      })}
    </>
  );
}
