import DOMPurify from "isomorphic-dompurify";

const CONFIG = {
  ALLOWED_TAGS: [
    "p",
    "br",
    "strong",
    "b",
    "em",
    "i",
    "u",
    "s",
    "del",
    "mark",
    "ol",
    "ul",
    "li",
    "h1",
    "h2",
    "h3",
    "blockquote",
    "a",
  ],
  ALLOWED_ATTR: ["href", "title", "rel", "target"],
};

export function sanitizeHtml(html: string): string {
  return DOMPurify.sanitize(html, CONFIG);
}
