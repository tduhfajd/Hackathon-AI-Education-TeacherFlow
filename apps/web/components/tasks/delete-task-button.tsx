"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import { tasks as tasksApi } from "@/lib/api-client";

interface Props {
  taskId: number;
  taskTitle: string;
  onDeleted: () => void;
  size?: "sm" | "default";
  variant?: "ghost" | "outline" | "destructive";
}

export function DeleteTaskButton({
  taskId,
  taskTitle,
  onDeleted,
  size = "sm",
  variant = "ghost",
}: Props) {
  const [busy, setBusy] = React.useState(false);

  const handleClick = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const ok = window.confirm(
      `Удалить задание «${taskTitle}»?\n\nВсе варианты и ссылки для учеников будут удалены без возможности восстановления.`
    );
    if (!ok) return;
    setBusy(true);
    try {
      await tasksApi.delete(taskId);
      onDeleted();
    } catch {
      window.alert("Не удалось удалить задание. Попробуйте ещё раз.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Button
      type="button"
      variant={variant}
      size={size}
      disabled={busy}
      className="text-destructive hover:text-destructive"
      aria-label="Удалить задание"
      onClick={(e) => void handleClick(e)}
    >
      {busy ? "…" : "Удалить"}
    </Button>
  );
}
