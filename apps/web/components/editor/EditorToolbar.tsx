"use client";

import * as React from "react";
import type { Editor } from "@tiptap/react";

import { ApiError, media as mediaApi } from "@/lib/api-client";

interface ToolbarButtonProps {
  onClick: () => void;
  active?: boolean;
  title: string;
  children: React.ReactNode;
}

function ToolbarButton({ onClick, active, title, children }: ToolbarButtonProps) {
  return (
    <button
      type="button"
      onMouseDown={(e) => {
        e.preventDefault();
        onClick();
      }}
      title={title}
      className={`rounded px-1.5 py-0.5 text-sm transition-colors hover:bg-muted ${
        active ? "bg-muted font-semibold text-foreground" : "text-muted-foreground"
      }`}
    >
      {children}
    </button>
  );
}

function promptHttpsUrl(label: string): string | null {
  const raw = window.prompt(label);
  if (raw === null) return null;
  const url = raw.trim();
  if (!url) return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
      window.alert("Нужна ссылка http:// или https://");
      return null;
    }
    return url;
  } catch {
    window.alert("Некорректная ссылка.");
    return null;
  }
}

interface EditorToolbarProps {
  editor: Editor;
  /** When true, show upload-from-disk (stored on server, URL in HTML). */
  enableImageUpload?: boolean;
}

export function EditorToolbar({
  editor,
  enableImageUpload = false,
}: EditorToolbarProps) {
  const fileInputRef = React.useRef<HTMLInputElement>(null);
  const setLink = () => {
    const previous = editor.getAttributes("link").href as string | undefined;
    const raw = window.prompt(
      previous
        ? `Ссылка (сейчас: ${previous}). Пусто — убрать:`
        : "Адрес ссылки (https://…):",
    );
    if (raw === null) return;
    const trimmed = raw.trim();
    if (!trimmed) {
      editor.chain().focus().extendMarkRange("link").unsetLink().run();
      return;
    }
    try {
      const parsed = new URL(trimmed);
      if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
        window.alert("Нужна ссылка http:// или https://");
        return;
      }
    } catch {
      window.alert("Некорректная ссылка.");
      return;
    }
    editor.chain().focus().extendMarkRange("link").setLink({ href: trimmed }).run();
  };

  const insertInlineMath = () => {
    const raw = window.prompt(
      "Формула LaTeX (например x^2 + 5x - 14). Пусто — отмена:",
    );
    if (raw === null) return;
    const latex = raw.trim();
    if (!latex) return;
    editor.chain().focus().insertInlineMath({ latex }).run();
  };

  const insertBlockMath = () => {
    const raw = window.prompt(
      "Блочная формула LaTeX (например \\frac{a}{b}). Пусто — отмена:",
    );
    if (raw === null) return;
    const latex = raw.trim();
    if (!latex) return;
    editor.chain().focus().insertBlockMath({ latex }).run();
  };

  const insertImageUrl = () => {
    const url = promptHttpsUrl("Адрес картинки (https://…):");
    if (!url) return;
    const alt =
      window.prompt("Подпись к рисунку (для экспорта и ИИ, необязательно):") ??
      "";
    editor
      .chain()
      .focus()
      .setImage({ src: url, alt: alt.trim() || undefined })
      .run();
  };

  const onImageFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    try {
      const uploaded = await mediaApi.uploadImage(file);
      const alt =
        window.prompt("Подпись к рисунку (необязательно):") ?? "";
      editor
        .chain()
        .focus()
        .setImage({ src: uploaded.url, alt: alt.trim() || undefined })
        .run();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.message : "Не удалось загрузить файл";
      window.alert(msg);
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-0.5 border-b px-2 py-1.5">
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleBold().run()}
        active={editor.isActive("bold")}
        title="Жирный"
      >
        B
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleItalic().run()}
        active={editor.isActive("italic")}
        title="Курсив"
      >
        <em>I</em>
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleUnderline().run()}
        active={editor.isActive("underline")}
        title="Подчёркнутый"
      >
        <span className="underline">U</span>
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleHighlight().run()}
        active={editor.isActive("highlight")}
        title="Выделить"
      >
        ✦
      </ToolbarButton>

      <div className="mx-1 h-4 w-px bg-border" />

      <ToolbarButton
        onClick={() => editor.chain().focus().toggleHeading({ level: 1 }).run()}
        active={editor.isActive("heading", { level: 1 })}
        title="Заголовок 1"
      >
        H1
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleHeading({ level: 2 }).run()}
        active={editor.isActive("heading", { level: 2 })}
        title="Заголовок 2"
      >
        H2
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleHeading({ level: 3 }).run()}
        active={editor.isActive("heading", { level: 3 })}
        title="Заголовок 3"
      >
        H3
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleStrike().run()}
        active={editor.isActive("strike")}
        title="Зачёркнутый"
      >
        <span className="line-through">S</span>
      </ToolbarButton>

      <div className="mx-1 h-4 w-px bg-border" />

      <ToolbarButton
        onClick={() => editor.chain().focus().toggleBulletList().run()}
        active={editor.isActive("bulletList")}
        title="Маркированный список"
      >
        • —
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleOrderedList().run()}
        active={editor.isActive("orderedList")}
        title="Нумерованный список"
      >
        1.
      </ToolbarButton>

      <div className="mx-1 h-4 w-px bg-border" />

      <ToolbarButton
        onClick={() => editor.chain().focus().toggleBlockquote().run()}
        active={editor.isActive("blockquote")}
        title="Цитата"
      >
        ❝
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().toggleCode().run()}
        active={editor.isActive("code")}
        title="Код"
      >
        `
      </ToolbarButton>

      <div className="mx-1 h-4 w-px bg-border" />

      <ToolbarButton
        onClick={insertInlineMath}
        active={editor.isActive("inlineMath")}
        title="Вставить формулу (LaTeX)"
      >
        𝑓
      </ToolbarButton>
      <ToolbarButton
        onClick={insertBlockMath}
        active={editor.isActive("blockMath")}
        title="Вставить блочную формулу"
      >
        ∑
      </ToolbarButton>

      <div className="mx-1 h-4 w-px bg-border" />

      <ToolbarButton
        onClick={setLink}
        active={editor.isActive("link")}
        title="Ссылка"
      >
        Ссыл
      </ToolbarButton>
      <ToolbarButton
        onClick={() =>
          editor
            .chain()
            .focus()
            .insertTable({ rows: 3, cols: 3, withHeaderRow: true })
            .run()
        }
        title="Вставить таблицу 3×3"
      >
        Таб
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().addRowAfter().run()}
        title="Добавить строку в таблице"
      >
        +↵
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().addColumnAfter().run()}
        title="Добавить столбец в таблице"
      >
        +|
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().deleteTable().run()}
        title="Удалить таблицу"
      >
        ⊟
      </ToolbarButton>
      {enableImageUpload ? (
        <>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif"
            className="hidden"
            onChange={(e) => void onImageFile(e)}
          />
          <ToolbarButton
            onClick={() => fileInputRef.current?.click()}
            title="Загрузить рисунок с компьютера (до 2 МБ)"
          >
            Фото
          </ToolbarButton>
        </>
      ) : null}
      <ToolbarButton onClick={insertImageUrl} title="Вставить рисунок по ссылке">
        URL
      </ToolbarButton>

      <div className="flex-1" />

      <ToolbarButton
        onClick={() => editor.chain().focus().undo().run()}
        title="Отменить"
      >
        ↩
      </ToolbarButton>
      <ToolbarButton
        onClick={() => editor.chain().focus().redo().run()}
        title="Повторить"
      >
        ↪
      </ToolbarButton>
    </div>
  );
}
