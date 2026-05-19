/**
 * Thin BFF wrapper around the FastAPI backend.
 *
 * In dev: requests go through Next.js rewrites (next.config.js) — `/api/*` is
 * proxied to API_URL (default http://localhost:8000).
 * In prod (docker compose): nginx terminates `/api/` → api:8000, so this client
 * just calls relative paths.
 *
 * Real auth-cookie passthrough + typed routes land in PR Day 4.
 */

const BASE = "/api";

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { Accept: "application/json", ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}
