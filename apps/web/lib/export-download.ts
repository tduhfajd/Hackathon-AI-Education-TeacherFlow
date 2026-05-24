/** Authenticated export fetch for downloads and inline PDF preview. */

export async function fetchExportBlob(
  path: string,
  opts?: { method?: "GET" | "POST" }
): Promise<Blob | null> {
  const token =
    typeof window !== "undefined"
      ? window.localStorage.getItem("tf_access_token")
      : null;
  const res = await fetch(path, {
    method: opts?.method ?? "GET",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) return null;
  return res.blob();
}

export async function downloadExportFile(
  path: string,
  filename: string,
  opts?: { method?: "GET" | "POST" }
) {
  const blob = await fetchExportBlob(path, opts);
  if (!blob) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}
