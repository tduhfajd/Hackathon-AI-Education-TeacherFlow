"use client";

import * as React from "react";
import { createPortal } from "react-dom";

import { ProductIcon } from "@/components/icons/product-icon";
import { PdfPreviewModal } from "@/components/variants/pdf-preview-modal";
import { Button } from "@/components/ui/button";
import { downloadExportFile } from "@/lib/export-download";
import { variantSets as variantSetsApi } from "@/lib/api-client";
import { cn } from "@/lib/utils";

interface Props {
  variantSetId: number;
  title?: string;
  disabled?: boolean;
}

type MenuItem = { label: string; run: () => void; group?: "pdf" | "zip" | "docx" };

export function ExportDownloadMenu({
  variantSetId,
  title = "worksheet",
  disabled = false,
}: Props) {
  const [open, setOpen] = React.useState(false);
  const [previewOpen, setPreviewOpen] = React.useState(false);
  const [showVariantNumber, setShowVariantNumber] = React.useState(true);
  const [menuStyle, setMenuStyle] = React.useState<React.CSSProperties | null>(
    null,
  );
  const triggerRef = React.useRef<HTMLButtonElement>(null);
  const slug = title.replace(/[^\w\u0400-\u04FF-]+/g, "_").slice(0, 40) || "worksheet";

  const updateMenuPosition = React.useCallback(() => {
    const el = triggerRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const gap = 6;
    const maxHeight = Math.min(360, window.innerHeight - rect.bottom - gap - 16);
    setMenuStyle({
      position: "fixed",
      top: rect.bottom + gap,
      left: Math.max(8, rect.right - 280),
      width: 280,
      maxHeight: maxHeight > 120 ? maxHeight : undefined,
      zIndex: 200,
    });
  }, []);

  React.useLayoutEffect(() => {
    if (!open) {
      setMenuStyle(null);
      return;
    }
    updateMenuPosition();
    const onScrollOrResize = () => updateMenuPosition();
    window.addEventListener("scroll", onScrollOrResize, true);
    window.addEventListener("resize", onScrollOrResize);
    return () => {
      window.removeEventListener("scroll", onScrollOrResize, true);
      window.removeEventListener("resize", onScrollOrResize);
    };
  }, [open, updateMenuPosition]);

  React.useEffect(() => {
    if (!open) return;
    const onDocClick = (e: MouseEvent) => {
      const target = e.target as Node;
      if (triggerRef.current?.contains(target)) return;
      const panel = document.getElementById("export-download-menu-panel");
      if (panel?.contains(target)) return;
      setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const studentHandoutOpts = {
    layout: "handout" as const,
    include_answers: false,
    show_variant_number: showVariantNumber,
  };

  const items: MenuItem[] = [
    {
      label: "Предпросмотр PDF для класса",
      group: "pdf",
      run: () => setPreviewOpen(true),
    },
    {
      label: "PDF для класса (все варианты)",
      group: "pdf",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportPdf(variantSetId, studentHandoutOpts),
          `${slug}_razdatka.pdf`,
        ),
    },
    {
      label: "PDF + ответы (один файл)",
      group: "pdf",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportPdf(variantSetId, {
            layout: "handout",
            include_answers: true,
          }),
          `${slug}_with_answers.pdf`,
        ),
    },
    {
      label: "Только ответы (PDF)",
      group: "pdf",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportPdf(variantSetId, { answers_only: true }),
          `${slug}_answers_only.pdf`,
        ),
    },
    {
      label: "ZIP — PDF на каждый вариант",
      group: "zip",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportZip(variantSetId, {
            include_answers: false,
            show_variant_number: showVariantNumber,
          }),
          `${slug}_variants.zip`,
        ),
    },
    {
      label: "ZIP + ответы отдельным файлом",
      group: "zip",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportZip(variantSetId, { include_answers: true }),
          `${slug}_variants_with_answers.zip`,
        ),
    },
    {
      label: "DOCX для класса (без ключей)",
      group: "docx",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportDocx(variantSetId, studentHandoutOpts),
          `${slug}_razdatka.docx`,
        ),
    },
    {
      label: "DOCX + ответы",
      group: "docx",
      run: () =>
        downloadExportFile(
          variantSetsApi.exportDocx(variantSetId, {
            layout: "handout",
            include_answers: true,
          }),
          `${slug}_with_answers.docx`,
        ),
    },
  ];

  const menuPanel =
    open && menuStyle ? (
      <div
        id="export-download-menu-panel"
        role="menu"
        aria-label="Скачать"
        style={menuStyle}
        className="overflow-y-auto rounded-lg border border-border bg-card py-1.5 text-card-foreground shadow-lg ring-1 ring-black/5"
      >
        <label className="flex cursor-pointer items-start gap-2 border-b border-border px-3 py-2.5 text-left text-sm leading-snug">
          <input
            type="checkbox"
            className="mt-0.5"
            checked={showVariantNumber}
            onChange={(e) => setShowVariantNumber(e.target.checked)}
          />
          <span>
            Печатать номер варианта на листе ученика
            <span className="mt-0.5 block text-xs text-muted-foreground">
              По умолчанию включено. Снимите галочку, чтобы ученикам было сложнее
              сравнить задания по номеру варианта
            </span>
          </span>
        </label>
        {items.map((item, index) => {
          const prev = items[index - 1];
          const showDivider =
            index > 0 && prev?.group && item.group && prev.group !== item.group;
          return (
            <React.Fragment key={item.label}>
              {showDivider ? (
                <div className="my-1 border-t border-border" role="separator" />
              ) : null}
              <button
                type="button"
                role="menuitem"
                className={cn(
                  "block w-full px-3 py-2.5 text-left text-sm leading-snug",
                  "text-foreground transition-colors hover:bg-muted focus-visible:bg-muted focus-visible:outline-none",
                )}
                onClick={() => {
                  setOpen(false);
                  item.run();
                }}
              >
                {item.label}
              </button>
            </React.Fragment>
          );
        })}
      </div>
    ) : null;

  return (
    <>
      <Button
        ref={triggerRef}
        variant="outline"
        size="sm"
        type="button"
        className="gap-2"
        aria-expanded={open}
        aria-haspopup="menu"
        disabled={disabled}
        title={
          disabled
            ? "Дождитесь окончания проверки качества"
            : undefined
        }
        onClick={() => setOpen((v) => !v)}
      >
        <ProductIcon name="download" size="sm" />
        Скачать
        <span className="text-muted-foreground" aria-hidden>
          ▾
        </span>
      </Button>

      {typeof document !== "undefined" && menuPanel
        ? createPortal(menuPanel, document.body)
        : null}

      <PdfPreviewModal
        open={previewOpen}
        onClose={() => setPreviewOpen(false)}
        variantSetId={variantSetId}
        showVariantNumber={showVariantNumber}
      />
    </>
  );
}
