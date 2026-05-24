"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import { fetchExportBlob } from "@/lib/export-download";
import { variantSets as variantSetsApi } from "@/lib/api-client";

interface Props {
  open: boolean;
  onClose: () => void;
  variantSetId: number;
  showVariantNumber?: boolean;
}

export function PdfPreviewModal({
  open,
  onClose,
  variantSetId,
  showVariantNumber = false,
}: Props) {
  const [blobUrl, setBlobUrl] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (!open) return;

    let cancelled = false;
    let objectUrl: string | null = null;

    const load = async () => {
      setLoading(true);
      setError(null);
      setBlobUrl(null);

      const blob = await fetchExportBlob(
        variantSetsApi.exportPdf(variantSetId, {
          layout: "handout",
          include_answers: false,
          show_variant_number: showVariantNumber,
        })
      );

      if (cancelled) return;

      if (!blob) {
        setError("Не удалось сформировать PDF. Попробуйте скачать файл.");
        setLoading(false);
        return;
      }

      objectUrl = URL.createObjectURL(blob);
      setBlobUrl(objectUrl);
      setLoading(false);
    };

    void load();

    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [open, variantSetId, showVariantNumber]);

  React.useEffect(() => {
    if (open) return;
    setBlobUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
    setError(null);
    setLoading(false);
  }, [open]);

  React.useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="pdf-preview-title"
      onClick={onClose}
    >
      <div
        className="flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-lg border bg-background shadow-lg"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="flex items-center justify-between gap-3 border-b px-4 py-3">
          <h2 id="pdf-preview-title" className="text-sm font-semibold">
            Предпросмотр PDF для класса
          </h2>
          <Button variant="outline" size="sm" type="button" onClick={onClose}>
            Закрыть
          </Button>
        </header>

        <div className="min-h-[50vh] flex-1 bg-muted/30">
          {loading && (
            <p className="flex h-[70vh] items-center justify-center text-sm text-muted-foreground">
              Формируем PDF…
            </p>
          )}
          {error && (
            <p className="flex h-[70vh] items-center justify-center px-6 text-sm text-destructive">
              {error}
            </p>
          )}
          {blobUrl && !loading && (
            <iframe
              src={blobUrl}
              title="Предпросмотр PDF"
              className="h-[75vh] w-full border-0 bg-white"
            />
          )}
        </div>
      </div>
    </div>
  );
}
