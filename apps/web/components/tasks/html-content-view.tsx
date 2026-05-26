"use client";

import { useMemo } from "react";

import { renderMathInHtml } from "@/lib/math/render-math-in-html";
import { sanitizeHtml } from "@/lib/sanitize-html";

interface Props {
  html: string;
  className?: string;
}

/** Read-only rich text with KaTeX + the same tag allowlist as the API export path. */
export function HtmlContentView({ html, className }: Props) {
  const safe = useMemo(
    () => sanitizeHtml(renderMathInHtml(html)),
    [html],
  );
  return (
    <div
      className={`prose prose-sm max-w-none text-sm leading-relaxed [&_ol]:list-decimal [&_ol]:pl-5 [&_ol.task-items]:m-0 [&_ol.task-items]:list-none [&_ol.task-items]:pl-0 [&_ol.task-items>li]:pl-0 [&_ul]:list-disc [&_ul]:pl-5 [&_table]:w-full [&_td]:border [&_td]:border-border [&_td]:p-2 [&_th]:border [&_th]:border-border [&_th]:bg-muted/50 [&_th]:p-2 [&_img]:max-w-full [&_.math-block]:my-3 [&_.katex-display]:my-3 [&_.math-inline]:ml-[0.2em] [&_.math-inline]:mr-[0.05em] ${className ?? ""}`}
      dangerouslySetInnerHTML={{ __html: safe }}
    />
  );
}
