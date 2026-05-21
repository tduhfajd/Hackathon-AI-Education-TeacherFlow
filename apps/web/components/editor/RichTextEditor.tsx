"use client";

import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import Highlight from "@tiptap/extension-highlight";
import Underline from "@tiptap/extension-underline";
import Link from "@tiptap/extension-link";
import Typography from "@tiptap/extension-typography";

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
      Typography,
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
      {showToolbar && editable && <EditorToolbar editor={editor} />}
      {editable && <EditorBubbleMenu editor={editor} />}
      <div className="px-2 py-1">
        <EditorContent editor={editor} />
      </div>
    </div>
  );
}
