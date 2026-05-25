import type { ReactNode } from "react";

const NUMBERED_LINE = /^\d+\.\s+/;
const BULLET_LINE = /^[-•*]\s+/;
const BOLD_SEGMENT = /(\*\*[^*]+\*\*)/g;

function splitBlocks(answer: string): string[] {
  return answer.split(/\n\n+/).map((b) => b.trim()).filter(Boolean);
}

function splitLines(block: string): string[] {
  return block
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

function formatInline(text: string): ReactNode {
  const parts = text.split(BOLD_SEGMENT).filter((p) => p.length > 0);
  if (parts.length === 1 && !parts[0].startsWith("**")) {
    return text;
  }
  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={index} className="font-medium text-foreground">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <span key={index}>{part}</span>;
  });
}

type FaqAnswerProps = {
  answer: string;
};

/** Renders FAQ answer text with paragraphs and numbered/bullet lists. */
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
                  {formatInline(line.replace(NUMBERED_LINE, ""))}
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
                  {formatInline(line.replace(BULLET_LINE, ""))}
                </li>
              ))}
            </ul>
          );
        }

        if (lines.length === 1) {
          return (
            <p key={blockIndex}>{formatInline(lines[0])}</p>
          );
        }

        return (
          <div key={blockIndex} className="space-y-2">
            {lines.map((line, lineIndex) => (
              <p key={lineIndex}>{formatInline(line)}</p>
            ))}
          </div>
        );
      })}
    </>
  );
}
