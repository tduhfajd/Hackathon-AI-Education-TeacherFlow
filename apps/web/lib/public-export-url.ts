/**
 * Public share PDF/DOCX downloads use `/api/share/...` on the main app host (Next rewrite).
 * On share.teacherflow.ru only nginx→web is configured — route via api.teacherflow.ru.
 */
export function resolveShareExportUrl(apiPath: string): string {
  if (typeof window === "undefined") return apiPath;
  if (!apiPath.startsWith("/api/share/")) return apiPath;

  const apiOrigin = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "");
  if (!apiOrigin) return apiPath;

  const host = window.location.hostname;
  const onShareHost =
    host === "share.teacherflow.ru" || host.startsWith("share.");

  if (onShareHost) {
    return `${apiOrigin}${apiPath.slice(4)}`;
  }
  return apiPath;
}
