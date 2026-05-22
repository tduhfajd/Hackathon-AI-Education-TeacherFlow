"use client";

import * as React from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import { PdfPreviewModal } from "@/components/variants/pdf-preview-modal";
import { Button } from "@/components/ui/button";
import { downloadExportFile } from "@/lib/export-download";
import { variantSets as variantSetsApi } from "@/lib/api-client";

interface Props {
  variantSetId: number;
  title?: string;
}

export function ExportDownloadMenu({ variantSetId, title = "worksheet" }: Props) {
  const [open, setOpen] = React.useState(false);
  const [previewOpen, setPreviewOpen] = React.useState(false);
  const rootRef = React.useRef<HTMLDivElement>(null);
  const slug = title.replace(/[^\w\u0400-\u04FF-]+/g, "_").slice(0, 40) || "worksheet";

  React.useEffect(() => {
    if (!open) return;
    const onDocClick = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [open]);

  const items: { label: string; run: () => void }[] = [
    {
      label: "Предпросмотр PDF для класса",
      run: () => setPreviewOpen(true),
    },
    {
      label: "PDF для класса (все варианты)",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportPdf(variantSetId, {
            layout: "handout",
            include_answers: false,
          }),
          `${slug}_razdatka.pdf`
        ),
    },
    {
      label: "PDF + ответы (один файл)",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportPdf(variantSetId, {
            layout: "handout",
            include_answers: true,
          }),
          `${slug}_with_answers.pdf`
        ),
    },
    {
      label: "Только ответы (PDF)",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportPdf(variantSetId, { answers_only: true }),
          `${slug}_answers_only.pdf`
        ),
    },
    {
      label: "ZIP — PDF на каждый вариант",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportZip(variantSetId, { include_answers: false }),
          `${slug}_variants.zip`
        ),
    },
    {
      label: "ZIP + ответы отдельным файлом",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportZip(variantSetId, { include_answers: true }),
          `${slug}_variants_with_answers.zip`
        ),
    },
    {
      label: "DOCX для класса",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportDocx(variantSetId, {
            layout: "handout",
            include_answers: false,
          }),
          `${slug}_razdatka.docx`
        ),
    },
  ];

  return (
    <>
      <div ref={rootRef} className="relative">
        <Button
          variant="outline"
          size="sm"
          type="button"
          className="gap-2"
          aria-expanded={open}
          aria-haspopup="menu"
          onClick={() => setOpen((v) => !v)}
        >
          <ProductIcon name="download" size="sm" />
          Скачать ▾
        </Button>
        {open ? (
          <div
            role="menu"
            className="absolute right-0 z-20 mt-1 min-w-[16rem] rounded-md border bg-popover py-1 shadow-md"
          >
            {items.map((item) => (
              <button
                key={item.label}
                type="button"
                role="menuitem"
                className="block w-full px-3 py-2 text-left text-sm hover:bg-accent"
                onClick={() => {
                  setOpen(false);
                  item.run();
                }}
              >
                {item.label}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <PdfPreviewModal
        open={previewOpen}
        onClose={() => setPreviewOpen(false)}
        variantSetId={variantSetId}
      />
    </>
  );
}
