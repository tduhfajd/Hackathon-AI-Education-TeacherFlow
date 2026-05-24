"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { Button } from "@/components/ui/button";

export function AssignClassButtonDemo() {
  return (
    <HelpUiDemo
      title="Раздать классу"
      caption="После генерации на странице задания. Откроется выбор класса и режим раздачи (по одному варианту на ученика)."
    >
      <Button variant="outline" size="sm" className="gap-2" disabled>
        <ProductIcon name="users" size="sm" />
        Раздать классу
      </Button>
    </HelpUiDemo>
  );
}
