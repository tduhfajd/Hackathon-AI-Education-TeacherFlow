"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

/** Live import block from the class detail page. */
export function ClassMemberImportDemo() {
  return (
    <HelpUiDemo
      title="Вставить список учеников"
      caption="По одному имени на строку. «Предпросмотр» покажет, кого система распознала, затем «Добавить в класс»."
    >
      <div className="space-y-3 rounded-lg border border-border bg-card p-4 shadow-sm">
        <Textarea
          readOnly
          className="min-h-[100px] bg-background"
          value={"Иванов Иван\nПетрова Мария\nСидоров Пётр"}
        />
        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="outline" size="sm" disabled>
            Предпросмотр
          </Button>
          <Button type="button" size="sm" disabled>
            Добавить в класс
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          Предпросмотр: 3 имени · также можно импортировать .docx
        </p>
      </div>
    </HelpUiDemo>
  );
}
