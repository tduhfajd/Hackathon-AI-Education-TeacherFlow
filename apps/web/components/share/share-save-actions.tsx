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

function exportBasename(title: string, variantIndex?: number): string {
  const base =
    title.replace(/[^\w\u0400-\u04FF-]+/g, "_").slice(0, 40) || "worksheet";
  return variantIndex != null ? `${base}_variant_${variantIndex}` : base;
}

export function ShareSaveActions({ slug, title, variantIndex }: Props) {
  const [downloading, setDownloading] = React.useState<"pdf" | "docx" | null>(
    null
  );
  const [error, setError] = React.useState<string | null>(null);

  const basename = exportBasename(title, variantIndex);

  const runDownload = async (format: "pdf" | "docx") => {
    setError(null);
    setDownloading(format);
    const path =
      format === "pdf" ? shareApi.pdfPath(slug) : shareApi.docxPath(slug);
    const filename = `${basename}.${format}`;
    try {
      await downloadExportFile(path, filename, {
        onError: (msg) => setError(msg),
      });
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="share-actions mt-6 space-y-2">
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          onClick={() => void runDownload("pdf")}
          disabled={downloading !== null}
        >
          <ProductIcon name="download" size="sm" className="mr-2" />
          {downloading === "pdf" ? "Готовим PDF…" : "Скачать PDF"}
        </Button>
        <Button
          type="button"
          variant="outline"
          onClick={() => void runDownload("docx")}
          disabled={downloading !== null}
        >
          <ProductIcon name="file-text" size="sm" className="mr-2" />
          {downloading === "docx" ? "Готовим DOCX…" : "Скачать DOCX"}
        </Button>
      </div>
      {error ? (
        <p className="text-sm text-destructive" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
