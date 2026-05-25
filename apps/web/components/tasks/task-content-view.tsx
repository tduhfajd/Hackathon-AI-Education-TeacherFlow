"use client";

import { parseTaskContent } from "@/lib/format-task-content";

interface Props {
  text: string;
  className?: string;
}

/** Structured read-only view for worksheet plain text (numbered items, sections). */
export function TaskContentView({ text, className }: Props) {
  const blocks = parseTaskContent(text);

  if (blocks.length === 0) {
    return <p className={className}>—</p>;
  }

  return (
    <div className={`space-y-3 text-sm leading-relaxed ${className ?? ""}`}>
      {blocks.map((block, i) => {
        if (block.kind === "section") {
          return (
            <p key={i} className="font-semibold text-foreground">
              {block.text}
            </p>
          );
        }
        if (block.kind === "items") {
          return (
            <ol
              key={i}
              className="list-decimal space-y-2 pl-6 marker:font-medium"
            >
              {block.items.map((item, j) => (
                <li key={j} value={item.number} className="pl-1">
                  <span className="font-medium">{item.number})</span> {item.text}
                </li>
              ))}
            </ol>
          );
        }
        return (
          <p key={i} className="whitespace-pre-wrap text-foreground/90">
            {block.lines.join("\n")}
          </p>
        );
      })}
    </div>
  );
}
