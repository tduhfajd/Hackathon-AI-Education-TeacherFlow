"use client";

import * as React from "react";

import { Input } from "@/components/ui/input";
import { tasks as tasksApi, type Task } from "@/lib/api-client";

interface Props {
  task: Task;
  onUpdated: (task: Task) => void;
  className?: string;
  as?: "h1" | "span";
}

/** Inline rename for a task title (library row or task detail header). */
export function EditableTaskTitle({
  task,
  onUpdated,
  className,
  as = "span",
}: Props) {
  const [editing, setEditing] = React.useState(false);
  const [draft, setDraft] = React.useState(task.title);
  const [saving, setSaving] = React.useState(false);
  const inputRef = React.useRef<HTMLInputElement>(null);

  React.useEffect(() => {
    if (!editing) setDraft(task.title);
  }, [task.title, editing]);

  React.useEffect(() => {
    if (editing) inputRef.current?.focus();
  }, [editing]);

  const save = async () => {
    const next = draft.trim();
    if (!next || next === task.title) {
      setDraft(task.title);
      setEditing(false);
      return;
    }
    setSaving(true);
    try {
      const updated = await tasksApi.update(task.id, { title: next });
      onUpdated(updated);
      setEditing(false);
    } catch {
      setDraft(task.title);
    } finally {
      setSaving(false);
    }
  };

  const cancel = () => {
    setDraft(task.title);
    setEditing(false);
  };

  if (editing) {
    return (
      <form
        className={className}
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <Input
          ref={inputRef}
          value={draft}
          disabled={saving}
          maxLength={500}
          className="h-8 text-sm font-medium"
          aria-label="Название задания"
          onChange={(e) => setDraft(e.target.value)}
          onBlur={() => void save()}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              e.preventDefault();
              cancel();
            }
          }}
        />
      </form>
    );
  }

  const Tag = as === "h1" ? "h1" : "span";

  return (
    <Tag
      className={`cursor-text truncate font-medium hover:text-primary ${className ?? ""}`}
      title="Нажмите, чтобы переименовать"
      onClick={() => setEditing(true)}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          setEditing(true);
        }
      }}
      role="button"
      tabIndex={0}
    >
      {task.title}
    </Tag>
  );
}
