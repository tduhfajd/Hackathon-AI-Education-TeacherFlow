"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";

/** Static snapshot of the dashboard «Новое задание» form — no submit. */
export function TaskCreateFormDemo() {
  return (
    <HelpUiDemo
      title="Форма «Новое задание»"
      caption="На рабочем столе. После «Создать» откроется страница задания с эталоном."
    >
      <div className="space-y-4 rounded-lg border bg-card p-4">
        <div className="space-y-2">
          <Label htmlFor="help-demo-title">Название</Label>
          <Input
            id="help-demo-title"
            readOnly
            value="Линейное уравнение, 7 класс"
            className="bg-background"
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="help-demo-subject">Предмет</Label>
          <Select id="help-demo-subject" disabled value="math">
            <option value="math">Математика</option>
            <option value="english">Английский</option>
          </Select>
        </div>
        <div className="space-y-2">
          <Label>Условие</Label>
          <div className="min-h-[80px] rounded-md border bg-muted/20 px-3 py-2 text-sm text-muted-foreground">
            Решите уравнение 2x + 5 = 13…
          </div>
        </div>
        <div className="flex gap-2">
          <Button type="button" disabled>
            Создать задание
          </Button>
          <Button type="button" variant="outline" disabled>
            Отмена
          </Button>
        </div>
      </div>
    </HelpUiDemo>
  );
}
