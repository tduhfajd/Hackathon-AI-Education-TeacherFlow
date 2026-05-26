"use client";

import { HtmlContentView } from "@/components/tasks/html-content-view";
import { worksheetDisplayHtml } from "@/lib/format-task-content";

interface Props {
  text: string;
  className?: string;
}

/** Structured read-only view for worksheet plain text (numbered items, sections). */
export function TaskContentView({ text, className }: Props) {
  if (!text.trim()) {
    return <p className={className}>—</p>;
  }
  return (
    <HtmlContentView
      html={worksheetDisplayHtml(text)}
      className={className}
    />
  );
}
