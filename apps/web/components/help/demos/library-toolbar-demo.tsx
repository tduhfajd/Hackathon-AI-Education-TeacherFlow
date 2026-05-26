"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useSubjectCatalog } from "@/lib/use-subject-catalog";

/** Live library filter row — same controls as /library. */
export function LibraryToolbarDemo() {
  const { subjects, loading } = useSubjectCatalog();

  return (
    <HelpUiDemo
      title="Поиск и фильтры"
      caption="Строка поиска, предмет из каталога и тег темы. Список ниже обновляется автоматически."
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end">
        <Input
          readOnly
          value="Уравнения, 7 класс"
          aria-label="Поиск по названию"
          className="bg-background sm:min-w-[14rem] sm:flex-1"
        />
        <div className="space-y-1">
          <label htmlFor="help-lib-subject" className="text-xs text-muted-foreground">
            Предмет
          </label>
          <Select
            id="help-lib-subject"
            disabled
            value="math"
            className="h-9 min-w-[10rem] bg-background"
          >
            <option value="">Все предметы</option>
            {(loading ? [{ slug: "math", label: "Математика" }] : subjects).map(
              (s) => (
                <option key={s.slug} value={s.slug}>
                  {s.label}
                </option>
              )
            )}
          </Select>
        </div>
        <div className="space-y-1 sm:min-w-[12rem] sm:flex-1">
          <label htmlFor="help-lib-tag" className="text-xs text-muted-foreground">
            Тема (тег)
          </label>
          <Input
            id="help-lib-tag"
            readOnly
            value="алгебра"
            className="bg-background"
          />
        </div>
      </div>
    </HelpUiDemo>
  );
}
