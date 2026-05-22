"use client";

import * as React from "react";

import { RichTextEditor } from "@/components/editor";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { TaskContentView } from "@/components/tasks/task-content-view";
import { tasks as tasksApi, type Task } from "@/lib/api-client";
import { formatPlainTextToHtml } from "@/lib/format-task-content";

interface Props {
  task: Task;
  onUpdated: (task: Task) => void;
}

export function EditableReferenceBody({ task, onUpdated }: Props) {
  const [editing, setEditing] = React.useState(false);
  const [saveStatus, setSaveStatus] = React.useState<
    "saved" | "saving" | "dirty"
  >("saved");
  const saveTimer = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastSavedHtml = React.useRef(task.original_text_html ?? "");

  const displayHtml =
    task.original_text_html ?? formatPlainTextToHtml(task.original_text);

  const scheduleSave = React.useCallback(
    (html: string) => {
      setSaveStatus("dirty");
      if (saveTimer.current) clearTimeout(saveTimer.current);
      saveTimer.current = setTimeout(async () => {
        const trimmed = html.trim();
        if (!trimmed || trimmed === lastSavedHtml.current) {
          setSaveStatus("saved");
          return;
        }
        setSaveStatus("saving");
        try {
          const updated = await tasksApi.update(task.id, {
            original_text_html: trimmed,
          });
          lastSavedHtml.current = updated.original_text_html ?? trimmed;
          onUpdated(updated);
          setSaveStatus("saved");
        } catch {
          setSaveStatus("dirty");
        }
      }, 1000);
    },
    [task.id, onUpdated]
  );

  React.useEffect(() => {
    if (!editing) {
      lastSavedHtml.current = task.original_text_html ?? "";
    }
  }, [task.original_text_html, editing]);

  if (editing) {
    return (
      <div className="mt-4 space-y-2">
        <RichTextEditor
          value={task.original_text}
          valueHtml={task.original_text_html}
          onChangeHtml={scheduleSave}
          minHeight="200px"
          showToolbar
          enableImageUpload
          autoFocus
        />
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>
            {saveStatus === "saving" && "Сохранение…"}
            {saveStatus === "saved" && "✓ Сохранено"}
            {saveStatus === "dirty" && "Изменено"}
          </span>
          <button
            type="button"
            className="text-primary hover:underline"
            onClick={() => setEditing(false)}
          >
            Готово
          </button>
        </div>
      </div>
    );
  }

  return (
    <div
      className="group relative mt-4 cursor-text rounded-md border border-transparent p-2 -mx-2 hover:border-border"
      onClick={() => setEditing(true)}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setEditing(true);
        }
      }}
      role="button"
      tabIndex={0}
      title="Нажмите для редактирования эталона"
    >
      {task.original_text_html ? (
        <HtmlContentView html={displayHtml} />
      ) : (
        <TaskContentView text={task.original_text} />
      )}
      <span className="absolute right-2 top-2 hidden text-xs text-muted-foreground group-hover:inline">
        ✎ Редактировать
      </span>
    </div>
  );
}
