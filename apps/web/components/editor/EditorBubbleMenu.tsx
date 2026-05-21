"use client";

import type { Editor } from "@tiptap/react";
import { BubbleMenu } from "@tiptap/react/menus";

export function EditorBubbleMenu({ editor }: { editor: Editor }) {
  return (
    <BubbleMenu editor={editor}>
      <div className="flex items-center gap-1 rounded-md border bg-popover px-1.5 py-1 shadow-md">
        <button
          type="button"
          onMouseDown={(e) => {
            e.preventDefault();
            editor.chain().focus().toggleBold().run();
          }}
          className={`rounded px-1.5 py-0.5 text-xs font-medium hover:bg-muted ${
            editor.isActive("bold") ? "bg-muted" : ""
          }`}
        >
          B
        </button>
        <button
          type="button"
          onMouseDown={(e) => {
            e.preventDefault();
            editor.chain().focus().toggleItalic().run();
          }}
          className={`rounded px-1.5 py-0.5 text-xs italic hover:bg-muted ${
            editor.isActive("italic") ? "bg-muted" : ""
          }`}
        >
          I
        </button>
        <button
          type="button"
          onMouseDown={(e) => {
            e.preventDefault();
            editor.chain().focus().toggleHighlight().run();
          }}
          className={`rounded px-1.5 py-0.5 text-xs hover:bg-muted ${
            editor.isActive("highlight") ? "bg-muted" : ""
          }`}
        >
          ✦
        </button>
      </div>
    </BubbleMenu>
  );
}
