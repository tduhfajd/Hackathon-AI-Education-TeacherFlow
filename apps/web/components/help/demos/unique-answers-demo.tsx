"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";

/** Static replica of the checkbox on the task page (no separate export). */
export function UniqueAnswersDemo() {
  return (
    <HelpUiDemo title="Требовать разные ответы у вариантов">
      <label className="flex cursor-default items-start gap-2.5 rounded-lg border border-border bg-card px-3 py-2.5">
        <input
          type="checkbox"
          className="mt-0.5 size-4 shrink-0 accent-primary"
          checked
          readOnly
          disabled
        />
        <span className="space-y-0.5">
          <span className="block text-sm font-medium text-foreground">
            Требовать разные ответы у вариантов
          </span>
          <span className="block text-[11px] leading-snug text-muted-foreground">
            Если снять галочку, совпадение ответов не отправит вариант на
            автоматический repair (дубликаты формулировок по-прежнему
            проверяются).
          </span>
        </span>
      </label>
    </HelpUiDemo>
  );
}
