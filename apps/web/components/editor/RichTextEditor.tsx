"use client";

import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import Highlight from "@tiptap/extension-highlight";
import Underline from "@tiptap/extension-underline";
import Link from "@tiptap/extension-link";
import Image from "@tiptap/extension-image";
import { Table } from "@tiptap/extension-table";
import { TableRow } from "@tiptap/extension-table-row";
import { TableCell } from "@tiptap/extension-table-cell";
import { TableHeader } from "@tiptap/extension-table-header";
import Typography from "@tiptap/extension-typography";
import Mathematics from "@tiptap/extension-mathematics";

import { EditorToolbar } from "./EditorToolbar";
import { EditorBubbleMenu } from "./EditorBubbleMenu";
import "./editor.css";

interface Props {
  /** Plain text fallback when no HTML is stored yet. */
  value?: string;
  /** Stored TipTap HTML; takes precedence over `value` for initial content. */
  valueHtml?: string | null;
  onChangeText?: (text: string) => void;
  onChangeHtml?: (html: string) => void;
  placeholder?: string;
  editable?: boolean;
  minHeight?: string;
  showToolbar?: boolean;
  /** Server-backed upload for variants/reference editing (not base64). */
  enableImageUpload?: boolean;
  autoFocus?: boolean;
  className?: string;
}

function initialEditorContent(value?: string, valueHtml?: string | null): string {
  if (valueHtml?.trim()) return valueHtml;
  if (!value?.trim()) return "";
  return `<p>${value.replace(/\n/g, "</p><p>")}</p>`;
}

export function RichTextEditor({
  value,
  valueHtml,
  onChangeText,
  onChangeHtml,
  placeholder = "Начните вводить текст или введите «/» для команд…",
  editable = true,
  minHeight = "120px",
  showToolbar = true,
  enableImageUpload = false,
  autoFocus = false,
  className,
}: Props) {
  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: { levels: [1, 2, 3] },
      }),
      Placeholder.configure({ placeholder }),
      Highlight.configure({ multicolor: false }),
      Underline,
      Link.configure({ openOnClick: false }),
      Image.configure({ inline: true, allowBase64: false }),
      Table.configure({ resizable: false }),
      TableRow,
      TableHeader,
      TableCell,
      Typography,
      Mathematics.configure({
        katexOptions: {
          throwOnError: false,
          strict: "ignore",
        },
      }),
    ],
    content: initialEditorContent(value, valueHtml),
    editable,
    autofocus: autoFocus,
    immediatelyRender: false,
    onUpdate: ({ editor: ed }) => {
      onChangeText?.(ed.getText());
      onChangeHtml?.(ed.getHTML());
    },
    editorProps: {
      attributes: {
        class: "prose prose-sm max-w-none focus:outline-none px-1 py-1",
        style: `min-height: ${minHeight}`,
      },
    },
  });

  if (!editor) return null;

  return (
    <div className={`rounded-md border bg-background ${className ?? ""}`}>
      {showToolbar && editable && (
        <EditorToolbar editor={editor} enableImageUpload={enableImageUpload} />
      )}
      {showToolbar && editable && (
        <p className="border-b px-2 py-1 text-[11px] leading-snug text-muted-foreground">
          {enableImageUpload
            ? "Таблица, ссылка, рисунок с диска (Фото) или по URL. Для скана всего листа — «Загрузить файл» при создании."
            : "Таблица, ссылка, рисунок по URL. Скан листа — вкладка «Загрузить файл»."}
        </p>
      )}
      {/* Bubble menu only when there is no fixed toolbar — avoids duplicate B/I panel on select */}
      {editable && !showToolbar && <EditorBubbleMenu editor={editor} />}
      <div className="px-2 py-1">
        <EditorContent editor={editor} />
      </div>
    </div>
  );
}
