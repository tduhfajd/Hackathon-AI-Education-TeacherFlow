"use client";

import { sanitizeHtml } from "@/lib/sanitize-html";

interface Props {
  html: string;
  className?: string;
}

/** Read-only rich text with the same tag allowlist as the API export path. */
export function HtmlContentView({ html, className }: Props) {
  const safe = sanitizeHtml(html);
  return (
    <div
      className={`prose prose-sm max-w-none text-sm leading-relaxed [&_ol]:list-decimal [&_ol]:pl-5 [&_ul]:list-disc [&_ul]:pl-5 ${className ?? ""}`}
      dangerouslySetInnerHTML={{ __html: safe }}
    />
  );
}
