/**
 * Thin BFF wrapper around the FastAPI backend.
 *
 * In dev: requests go through Next.js rewrites (next.config.js) — `/api/*` is
 * proxied to API_URL (default http://localhost:8000).
 * In prod (docker compose): nginx terminates `/api/` → api:8000, so this client
 * just calls relative paths.
 *
 * Auth token is read from localStorage on every call. Server-side rendering
 * (RSC) cannot access localStorage, so all auth-requiring pages are client
 * components — acceptable trade-off for MVP. Day 6+ may move to httpOnly
 * cookies + Next middleware if SSR auth becomes required.
 */

const BASE = "/api";
const TOKEN_KEY = "tf_access_token";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly body: unknown,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
}

function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  init?: RequestInit
): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    method,
    headers: {
      Accept: "application/json",
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...authHeaders(),
      ...(init?.headers ?? {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    let parsed: unknown;
    try {
      parsed = await res.json();
    } catch {
      parsed = await res.text();
    }
    const detail =
      typeof parsed === "object" && parsed !== null && "detail" in parsed
        ? String((parsed as { detail: unknown }).detail)
        : `HTTP ${res.status}`;
    throw new ApiError(res.status, parsed, detail);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const apiGet = <T>(path: string, init?: RequestInit) =>
  request<T>("GET", path, undefined, init);

export const apiPost = <T>(path: string, body?: unknown, init?: RequestInit) =>
  request<T>("POST", path, body, init);

// --- Typed endpoints -------------------------------------------------------

export interface User {
  id: number;
  email: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export const auth = {
  signup: (email: string, password: string) =>
    apiPost<TokenResponse>("/auth/signup", { email, password }),
  login: (email: string, password: string) =>
    apiPost<TokenResponse>("/auth/login", { email, password }),
  me: () => apiGet<User>("/auth/me"),
};

export type Subject = "math" | "english";
export type SourceType = "text" | "pdf" | "docx" | "img";

export interface Task {
  id: number;
  title: string;
  subject: string;
  source_type: string;
  original_text: string;
  tags: string[];
  pinned: boolean;
  created_at: string;
}

export interface CreateTaskRequest {
  title: string;
  subject: Subject;
  original_text: string;
  source_type?: SourceType;
  tags?: string[];
}

export const tasks = {
  list: () => apiGet<Task[]>("/tasks"),
  get: (id: number) => apiGet<Task>(`/tasks/${id}`),
  create: (body: CreateTaskRequest) => apiPost<Task>("/tasks", body),
};
