"use client";

import { ClassCreateForm } from "@/components/classes/class-create-form";
import { HelpUiDemo } from "@/components/help/help-ui-demo";

export function ClassCreateFormDemo() {
  return (
    <HelpUiDemo
      title="Создать класс"
      caption="На странице «Классы». После создания откроется карточка класса — там добавляешь учеников."
    >
      <ClassCreateForm demo />
    </HelpUiDemo>
  );
}
