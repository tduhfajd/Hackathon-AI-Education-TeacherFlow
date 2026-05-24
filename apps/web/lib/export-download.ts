/** Authenticated export fetch for downloads and inline PDF preview. */

import { resolveShareExportUrl } from "@/lib/public-export-url";

function resolveExportPath(path: string): string {
  return resolveShareExportUrl(path);
}

export async function fetchExportBlob(
  path: string,
  opts?: { method?: "GET" | "POST" }
): Promise<Blob | null> {
  const token =
    typeof window !== "undefined"
      ? window.localStorage.getItem("tf_access_token")
      : null;
  const res = await fetch(resolveExportPath(path), {
    method: opts?.method ?? "GET",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) return null;
  return res.blob();
}

export async function downloadExportFile(
  path: string,
  filename: string,
  opts?: { method?: "GET" | "POST"; onError?: (message: string) => void }
): Promise<boolean> {
  const blob = await fetchExportBlob(path, opts);
  if (!blob) {
    opts?.onError?.("Не удалось скачать файл. Попробуйте ещё раз.");
    return false;
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
  return true;
}
