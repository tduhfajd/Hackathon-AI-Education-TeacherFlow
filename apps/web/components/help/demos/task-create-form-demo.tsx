"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { TaskCreateForm } from "@/components/tasks/task-create-form";

/** Live «Новое задание» form — same component as the dashboard. */
export function TaskCreateFormDemo() {
  return (
    <HelpUiDemo
      title="Форма «Новое задание»"
      caption="Как на рабочем столе: класс, каталог предметов (в т.ч. бета), текст или файл. Кнопки здесь только для показа."
    >
      <TaskCreateForm demo onCancel={() => {}} onCreated={() => {}} />
    </HelpUiDemo>
  );
}
