const NUMBERED_LINE = /^\d+\.\s+/;
const BULLET_LINE = /^[-•*]\s+/;

function splitBlocks(answer: string): string[] {
  return answer.split(/\n\n+/).map((b) => b.trim()).filter(Boolean);
}

function splitLines(block: string): string[] {
  return block
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

type FaqAnswerProps = {
  answer: string;
};

/** Renders FAQ answer text with paragraphs and numbered/bullet lists. */
export function FaqAnswer({ answer }: FaqAnswerProps) {
  const blocks = splitBlocks(answer);

  if (blocks.length === 0) {
    return <p>{answer}</p>;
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
                  {line.replace(NUMBERED_LINE, "")}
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
                  {line.replace(BULLET_LINE, "")}
                </li>
              ))}
            </ul>
          );
        }

        if (lines.length === 1) {
          return <p key={blockIndex}>{lines[0]}</p>;
        }

        return (
          <div key={blockIndex} className="space-y-2">
            {lines.map((line, lineIndex) => (
              <p key={lineIndex}>{line}</p>
            ))}
          </div>
        );
      })}
    </>
  );
}
