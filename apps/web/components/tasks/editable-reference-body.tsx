"use client";

import * as React from "react";

import { RichTextEditor } from "@/components/editor";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { ModificationHistory } from "@/components/variants/modification-history";
import { tasks as tasksApi, type Task } from "@/lib/api-client";
import { referenceBodyDisplayHtml } from "@/lib/format-task-content";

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
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
          <span>
            {saveStatus === "saving" && "Сохранение…"}
            {saveStatus === "saved" && "✓ Сохранено"}
            {saveStatus === "dirty" && "Изменено"}
          </span>
          <div className="flex items-center gap-3">
            <ModificationHistory
              scope="reference"
              taskId={task.id}
              onRolledBack={() => {
                void tasksApi.get(task.id).then(onUpdated);
              }}
            />
            <button
              type="button"
              className="text-primary hover:underline"
              onClick={() => setEditing(false)}
            >
              Готово
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mt-4 space-y-2">
      <div
        className="group relative cursor-text rounded-md border border-transparent p-2 -mx-2 hover:border-border"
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
        <HtmlContentView
          html={referenceBodyDisplayHtml(
            task.original_text,
            task.original_text_html
          )}
        />
        <span className="absolute right-2 top-2 hidden text-xs text-muted-foreground group-hover:inline">
          ✎ Редактировать
        </span>
      </div>
      <ModificationHistory
        scope="reference"
        taskId={task.id}
        onRolledBack={() => {
          void tasksApi.get(task.id).then(onUpdated);
        }}
      />
    </div>
  );
}
