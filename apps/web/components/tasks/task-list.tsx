"use client";

import Link from "next/link";

import { ProductIcon } from "@/components/icons/product-icon";
import type { Task } from "@/lib/api-client";
import { SUBJECT_ICONS } from "@/lib/icon-semantics";
import { resolveSubjectLabel } from "@/lib/subject-catalog-ui";

interface Props {
  tasks: Task[];
  subjectLabels?: Record<string, string>;
}

export function TaskList({ tasks, subjectLabels = {} }: Props) {
  if (tasks.length === 0) {
    return (
      <div className="rounded-lg border border-dashed bg-muted/20 p-8 text-center text-sm text-muted-foreground">
        У вас пока нет заданий. Нажмите «Новое задание», чтобы добавить первое.
      </div>
    );
  }

  return (
    <ul className="divide-y rounded-lg border bg-card">
      {tasks.map((task) => (
        <li key={task.id}>
          <Link
            href={`/tasks/${task.id}`}
            className="flex items-center justify-between gap-4 px-5 py-4 transition-colors hover:bg-muted/60"
          >
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium">{task.title}</p>
              <p className="mt-1 truncate text-xs text-muted-foreground">
                {task.original_text}
              </p>
            </div>
            <div className="flex flex-col items-end gap-1 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-2 py-0.5 text-secondary-foreground">
                <ProductIcon
                  name={
                    SUBJECT_ICONS[task.subject] ?? "file-text"
                  }
                  size="xs"
                />
                {resolveSubjectLabel(task.subject, subjectLabels)}
              </span>
              <time dateTime={task.created_at}>
                {formatDate(task.created_at)}
              </time>
            </div>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString("ru-RU", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}
