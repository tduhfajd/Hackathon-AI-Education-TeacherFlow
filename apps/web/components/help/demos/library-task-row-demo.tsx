"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";

/** Library list row chrome — matches /library card layout. */
export function LibraryTaskRowDemo() {
  return (
    <HelpUiDemo
      title="Строка задания в библиотеке"
      caption="Звёздочка закрепляет задание наверху. «Открыть» ведёт на страницу с эталоном и вариантами."
    >
      <ul className="divide-y rounded-lg border bg-card">
        <li className="flex items-stretch gap-2">
          <span
            className="px-4 py-4 text-lg leading-none text-amber-500"
            aria-hidden
          >
            ★
          </span>
          <div className="flex min-w-0 flex-1 items-center justify-between gap-4 py-4 pr-2">
            <div className="min-w-0 flex-1 space-y-1">
              <span className="block text-base font-medium text-foreground">
                Линейные уравнения, 7А
              </span>
              <span className="block truncate text-xs text-muted-foreground">
                Решите уравнение 2x + 5 = 13. Запишите ответ.
              </span>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              <div className="flex flex-col items-end gap-1">
                <span className="rounded-full bg-secondary px-2 py-0.5 text-xs text-secondary-foreground">
                  Математика
                </span>
                <span className="max-w-[8rem] truncate text-[10px] text-muted-foreground">
                  алгебра
                </span>
              </div>
              <span className="inline-flex h-9 items-center rounded-md border border-input bg-background px-3 text-sm font-medium text-muted-foreground">
                Открыть
              </span>
            </div>
          </div>
        </li>
      </ul>
    </HelpUiDemo>
  );
}
