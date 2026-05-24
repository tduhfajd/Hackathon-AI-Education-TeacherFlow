"use client";

import * as React from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import { downloadExportFile } from "@/lib/export-download";
import { share as shareApi } from "@/lib/api-client";

type Props = {
  slug: string;
  title: string;
  variantIndex?: number;
};

function pdfFilename(title: string, variantIndex?: number): string {
  const base =
    title.replace(/[^\w\u0400-\u04FF-]+/g, "_").slice(0, 40) || "worksheet";
  return variantIndex != null
    ? `${base}_variant_${variantIndex}.pdf`
    : `${base}.pdf`;
}

export function ShareSaveActions({ slug, title, variantIndex }: Props) {
  const [downloading, setDownloading] = React.useState(false);

  const onDownloadPdf = async () => {
    setDownloading(true);
    try {
      await downloadExportFile(
        shareApi.pdfPath(slug),
        pdfFilename(title, variantIndex)
      );
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="share-actions mt-6 flex flex-wrap gap-2">
      <Button
        type="button"
        onClick={() => void onDownloadPdf()}
        disabled={downloading}
      >
        <ProductIcon name="download" size="sm" className="mr-2" />
        {downloading ? "Готовим PDF…" : "Скачать PDF"}
      </Button>
      <Button type="button" variant="outline" onClick={() => window.print()}>
        <ProductIcon name="file-text" size="sm" className="mr-2" />
        Распечатать
      </Button>
    </div>
  );
}
