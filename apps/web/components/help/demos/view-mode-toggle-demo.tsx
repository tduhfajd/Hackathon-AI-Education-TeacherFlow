"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { Button } from "@/components/ui/button";

/** View switcher from the task page above variant cards. */
export function ViewModeToggleDemo() {
  return (
    <HelpUiDemo
      title="Режим просмотра"
      caption="«Карточки» — сетка вариантов. «Эталон vs вариант» — подсветка отличий от исходного условия."
    >
      <div className="flex gap-2">
        <Button variant="default" size="sm" className="gap-2" disabled>
          <ProductIcon name="layout-grid" size="sm" />
          Карточки
        </Button>
        <Button variant="outline" size="sm" className="gap-2" disabled>
          <ProductIcon name="git-compare" size="sm" />
          Эталон vs вариант
        </Button>
      </div>
    </HelpUiDemo>
  );
}
