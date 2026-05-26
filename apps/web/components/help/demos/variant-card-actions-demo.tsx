"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

/** Static chrome from a variant card header — no API calls. */
export function VariantCardActionsDemo() {
  return (
    <HelpUiDemo
      title="Действия на карточке варианта"
      caption="Поделиться — ссылка без ответа. PDF — один вариант. Уточнить и Перегенерировать — доработка через ИИ. Удалить — убрать карточку (минимум 2 в наборе)."
    >
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold">
          Вариант 2
          <Badge tone="success" className="ml-2 font-normal">
            Готов
          </Badge>
        </h3>
        <div className="flex flex-wrap gap-1">
          <Button variant="ghost" size="sm" disabled>
            <ProductIcon name="share-2" size="sm" className="mr-1" />
            Поделиться
          </Button>
          <Button variant="ghost" size="sm" disabled>
            PDF
          </Button>
          <Button variant="ghost" size="sm" disabled>
            Уточнить
          </Button>
          <Button variant="ghost" size="sm" disabled>
            Перегенерировать
          </Button>
          <Button variant="ghost" size="sm" disabled>
            Удалить
          </Button>
        </div>
      </header>
    </HelpUiDemo>
  );
}
