/** Authenticated export fetch for downloads and inline PDF preview. */

export async function fetchExportBlob(path: string): Promise<Blob | null> {
  const token =
    typeof window !== "undefined"
      ? window.localStorage.getItem("tf_access_token")
      : null;
  const res = await fetch(path, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) return null;
  return res.blob();
}

export async function downloadExportFile(path: string, filename: string) {
  const blob = await fetchExportBlob(path);
  if (!blob) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}
