"use client";

import { HelpUiDemo } from "@/components/help/help-ui-demo";
import { ExportDownloadMenu } from "@/components/variants/export-download-menu";
import { Button } from "@/components/ui/button";
import { ProductIcon } from "@/components/icons/product-icon";

/** Frozen export row: whole-set download + «На экран» as on the task page. */
export function ExportDownloadMenuDemo() {
  return (
    <HelpUiDemo
      title="Скачать комплект и показать на экране"
      caption="«Скачать» — PDF/DOCX/ZIP всего комплекта. «На экран» — крупный текст для проектора без ответов."
    >
      <div className="flex flex-wrap items-center gap-2">
        <ExportDownloadMenu variantSetId={0} title="demo" disabled />
        <Button variant="outline" size="sm" className="gap-2" disabled>
          <ProductIcon name="layout-grid" size="sm" />
          На экран
        </Button>
      </div>
    </HelpUiDemo>
  );
}
