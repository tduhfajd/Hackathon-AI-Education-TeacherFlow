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

export const apiPatch = <T>(path: string, body?: unknown, init?: RequestInit) =>
  request<T>("PATCH", path, body, init);

export const apiPut = <T>(path: string, body?: unknown, init?: RequestInit) =>
  request<T>("PUT", path, body, init);

export const apiDelete = <T>(path: string, init?: RequestInit) =>
  request<T>("DELETE", path, undefined, init);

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

/** Legacy demo slugs; catalog may expose more subjects. */
export type DemoSubject = "math" | "english";
export type SourceType = "text" | "pdf" | "docx" | "pptx" | "img";

export type RequiredStatus =
  | "required"
  | "conditional"
  | "profile_or_choice"
  | "required_transition";

export interface CatalogCourse {
  slug: string;
  label: string;
  grades: number[];
}

export interface CatalogSubject {
  slug: string;
  label: string;
  education_levels: string[];
  grades: number[];
  required_status: RequiredStatus;
  method_family: string;
  courses: CatalogCourse[];
  legacy_aliases?: string[];
}

export interface SubjectCatalog {
  catalog_version: string;
  source_basis: string[];
  subjects: CatalogSubject[];
}

export interface Task {
  id: number;
  title: string;
  subject: string;
  grade_level?: number | null;
  course_slug?: string | null;
  subject_catalog_version?: string | null;
  source_type: string;
  original_text: string;
  original_text_html?: string | null;
  tags: string[];
  pinned: boolean;
  created_at: string;
  /** Cached AnalyzerOutput from POST /tasks/{id}/analyze or last generation. */
  analyzed_profile?: Record<string, unknown> | null;
  /** Advisory methodical check of the эталон; null until a check is run. */
  methodical_advice?: MethodicalAdvice | null;
}

export interface AnalyzeTaskResponse {
  analyzed_profile: Record<string, unknown>;
  cache_hit: boolean;
}

export interface CreateTaskRequest {
  title: string;
  subject: string;
  grade_level?: number;
  course_slug?: string;
  original_text: string;
  original_text_html?: string;
  source_type?: SourceType;
  tags?: string[];
}

export interface PublicConfig {
  subject_catalog_enabled: boolean;
  subjects_all_enabled: boolean;
  demo_subject_slugs: string[];
  validated_method_families: string[];
}

export const config = {
  public: () => apiGet<PublicConfig>("/config/public"),
};

export const subjects = {
  catalog: (grade?: number) =>
    apiGet<SubjectCatalog>(
      grade !== undefined
        ? `/subjects/catalog?grade=${grade}`
        : "/subjects/catalog"
    ),
};

export interface PatchTaskRequest {
  title?: string;
  original_text?: string;
  original_text_html?: string;
}

export const tasks = {
  list: () => apiGet<Task[]>("/tasks"),
  get: (id: number) => apiGet<Task>(`/tasks/${id}`),
  analyze: (id: number, body?: { fixture_id?: string }) =>
    apiPost<AnalyzeTaskResponse>(`/tasks/${id}/analyze`, body ?? {}),
  /** Advisory methodical check of the reference task (эталон), before generation. */
  methodicalCheck: (
    id: number,
    body: { material_ids?: number[]; auto?: boolean; fixture_id?: string }
  ) => apiPost<MethodicalAdvice>(`/tasks/${id}/methodical-check`, body),
  create: (body: CreateTaskRequest) => apiPost<Task>("/tasks", body),
  update: (id: number, body: PatchTaskRequest) =>
    apiPatch<Task>(`/tasks/${id}`, body),
  delete: (id: number) => apiDelete<void>(`/tasks/${id}`),
  modificationEvents: (id: number, limit = 50) =>
    apiGet<ModificationEvent[]>(`/tasks/${id}/modification_events?limit=${limit}`),
  rollback: (id: number, eventId: number) =>
    apiPost<Task>(`/tasks/${id}/rollback`, { event_id: eventId }),
  upload: async (
    file: File,
    title: string,
    subject: string,
    options?: { grade_level?: number; course_slug?: string }
  ): Promise<Task> => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    form.append("subject", subject);
    if (options?.grade_level !== undefined) {
      form.append("grade_level", String(options.grade_level));
    }
    if (options?.course_slug) {
      form.append("course_slug", options.course_slug);
    }
    const token = getToken();
    const res = await fetch(`${BASE}/tasks/upload`, {
      method: "POST",
      headers: {
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: form,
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
    return res.json() as Promise<Task>;
  },
};

export interface MediaUploadResponse {
  url: string;
  media_id: string;
  content_type: string;
}

export const media = {
  uploadImage: async (file: File): Promise<MediaUploadResponse> => {
    const form = new FormData();
    form.append("file", file);
    const token = getToken();
    const res = await fetch(`${BASE}/media/upload`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: form,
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
    return res.json() as Promise<MediaUploadResponse>;
  },
};

// --- Variant sets + generation jobs ---------------------------------------

export type VariantSetStatus =
  | "pending"
  | "queued"
  | "running"
  | "ok"
  | "failed"
  | "partial";

export type VotingDecision = "keep" | "warn" | "repair" | "needs_review";

export interface StructuralVerdict {
  pass: boolean;
  missing_invariants: string[];
  extras: string[];
  score: number;
  reasoning: string;
}

export interface DifficultyVerdict {
  pass: boolean;
  delta_estimate: number;
  score: number;
  reasoning: string;
}

export interface SemanticVerdict {
  pass: boolean;
  duplicate_pairs: number[][];
  answer_collisions: { ids: number[]; answer: string }[];
  trivial_copies: number[][];
  score: number;
  reasoning: string;
}

/** Per-variant difficulty axes (Equivalence Proof fingerprint). */
export interface VariantProfileAxes {
  steps?: number;
  operations?: string[];
  bloom_level?: string;
  lexical_complexity?: string;
  answer_form?: string;
  numeric_range_class?: string | null;
  cefr_level?: string | null;
  grammar_targets?: string[] | null;
}

export interface VariantJudgeResults {
  /** Progressive UI: variants visible before judges finish. */
  draft?: boolean;
  structural?: StructuralVerdict;
  difficulty?: DifficultyVerdict;
  semantic?: SemanticVerdict;
  decision: VotingDecision | "pending";
  pass_count?: number;
  reasons?: string[];
  /** Per-axis source when persisted (llm vs deterministic). */
  judge_sources?: {
    structural?: string;
    difficulty?: string;
    semantic?: string;
  };
  profile?: VariantProfileAxes;
}

export interface VariantPayload {
  id: number;
  idx: number;
  content: string;
  content_html?: string | null;
  answer: string | null;
  judge_results_json: VariantJudgeResults | null;
  is_locked_by_user: boolean;
}

export interface LatestJob {
  id: number;
  status: string;
  step: string | null;
  error_code: string | null;
  error_detail: string | null;
  started_at: string | null;
  finished_at: string | null;
  llm_wallclock_ms: number;
  llm_calls_total?: number;
  llm_calls_skipped?: number;
  llm_tokens_total?: number;
}

export interface VariantSet {
  id: number;
  task_id: number;
  n_variants: number;
  status: VariantSetStatus;
  created_at: string;
  /**
   * Methodology fingerprint (P1-1, REVIEW §6.2). Always present — backed by
   * NOT NULL columns. Surfaced in the trust-strip above the variant grid.
   */
  policy_name: string;
  policy_version: string;
  profile: Record<string, unknown> | null;
  /** From params_json at generation time (P4-C). */
  quality_mode?: QualityMode;
  variants: VariantPayload[];
  latest_job: LatestJob | null;
  /** Advisory methodical-compliance result; null until a check is run. */
  methodical_advice?: MethodicalAdvice | null;
}

// --- Methodical materials + advisory compliance ---------------------------

export type MethodicalSeverity = "ok" | "warn";
export type MethodicalOverall = "aligned" | "minor_issues";

export interface MethodicalNote {
  severity: MethodicalSeverity;
  axis: string;
  message: string;
  variant_indexes: number[];
}

export interface MethodicalAdvice {
  status: "ok" | "error";
  overall: MethodicalOverall;
  notes: MethodicalNote[];
  material_ids: number[];
  checked_at: string | null;
  error?: string | null;
}

export type MaterialType =
  | "methodichka"
  | "rabochaya_programma"
  | "ktp"
  | "criteria"
  | "demoversiya"
  | "trebovaniya"
  | "custom";

export type MaterialScope = "general" | "subject";

export interface MethodicalMaterial {
  id: number;
  title: string;
  material_type: MaterialType;
  scope: MaterialScope;
  subject: string | null;
  grade_level: number | null;
  course_slug: string | null;
  topic_tag: string | null;
  source_type: string;
  char_count: number;
  has_blob: boolean;
  created_at: string;
  updated_at: string;
}

export interface MethodicalMaterialDetail extends MethodicalMaterial {
  extracted_text: string;
}

export interface MethodicalMaterialUpload extends MethodicalMaterial {
  truncated: boolean;
}

export interface MethodicalListParams {
  q?: string;
  subject?: string;
  grade?: number;
  material_type?: string;
  scope?: string;
}

export interface UploadMaterialFields {
  title: string;
  material_type: MaterialType;
  scope: MaterialScope;
  subject?: string;
  grade_level?: number;
  course_slug?: string;
  topic_tag?: string;
}

export interface UpdateMaterialRequest {
  title?: string;
  material_type?: MaterialType;
  scope?: MaterialScope;
  subject?: string;
  grade_level?: number;
  course_slug?: string;
  topic_tag?: string;
  extracted_text?: string;
}

export const methodical = {
  list: (params?: MethodicalListParams) => {
    const search = new URLSearchParams();
    if (params?.q?.trim()) search.set("q", params.q.trim());
    if (params?.subject?.trim()) search.set("subject", params.subject.trim());
    if (params?.grade !== undefined) search.set("grade", String(params.grade));
    if (params?.material_type) search.set("material_type", params.material_type);
    if (params?.scope) search.set("scope", params.scope);
    const qs = search.toString();
    return apiGet<MethodicalMaterial[]>(`/methodical${qs ? `?${qs}` : ""}`);
  },
  get: (id: number) =>
    apiGet<MethodicalMaterialDetail>(`/methodical/${id}`),
  update: (id: number, body: UpdateMaterialRequest) =>
    apiPatch<MethodicalMaterial>(`/methodical/${id}`, body),
  delete: (id: number) => apiDelete<void>(`/methodical/${id}`),
  downloadPath: (id: number) => `${BASE}/methodical/${id}/download`,
  upload: async (
    file: File,
    fields: UploadMaterialFields
  ): Promise<MethodicalMaterialUpload> => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", fields.title);
    form.append("material_type", fields.material_type);
    form.append("scope", fields.scope);
    if (fields.subject) form.append("subject", fields.subject);
    if (fields.grade_level !== undefined) {
      form.append("grade_level", String(fields.grade_level));
    }
    if (fields.course_slug) form.append("course_slug", fields.course_slug);
    if (fields.topic_tag) form.append("topic_tag", fields.topic_tag);
    const token = getToken();
    const res = await fetch(`${BASE}/methodical/upload`, {
      method: "POST",
      headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: form,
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
    return res.json() as Promise<MethodicalMaterialUpload>;
  },
};

export type VariationType =
  | "numbers"
  | "context"
  | "synonyms"
  | "order"
  | "units_names"
  | "step_reorder";

export const DEFAULT_VARIATION_TYPES: VariationType[] = [
  "numbers",
  "context",
  "synonyms",
];

export const ALL_VARIATION_TYPES: VariationType[] = [
  ...DEFAULT_VARIATION_TYPES,
  "order",
  "units_names",
  "step_reorder",
];

export type NumberRangeKind = "int" | "decimal" | "fraction";

export interface NumberRangeParams {
  kind?: NumberRangeKind;
  min?: number;
  max?: number;
}

export type QualityMode = "fast" | "full";

export interface CreateVariantSetRequest {
  task_id: number;
  n_variants: number;
  fixture_id: string;
  expected_answer?: string;
  /** Preferred: top-level field merged into params_json on the server. */
  variation_types?: VariationType[];
  quality_mode?: QualityMode;
  /** When false, answer collisions do not trigger semantic repair (§3.3.4). */
  require_unique_answers?: boolean;
  locked_fragments?: string[];
  number_range?: NumberRangeParams | null;
  params?: Record<string, unknown>;
}

export interface CreateVariantSetResponse {
  variant_set_id: number;
  job_id: number;
  status: VariantSetStatus;
  idempotent_replay: boolean;
}

export interface GenerationJob {
  id: number;
  variant_set_id: number;
  status: string;
  step: string | null;
  error_code: string | null;
  error_detail: string | null;
  started_at: string | null;
  finished_at: string | null;
  llm_wallclock_ms: number;
  llm_calls_total?: number;
  llm_calls_skipped?: number;
  llm_tokens_total?: number;
}

export interface RegenerateResponse {
  job_id: number;
  variant_set_id: number;
  variant_idx: number;
  status: "queued";
}

export interface ModificationEvent {
  id: number;
  event_type: string;
  task_id: number | null;
  variant_set_id: number | null;
  variant_id: number | null;
  detail: Record<string, unknown>;
  created_at: string;
}

export interface StatsSummary {
  tasks_count: number;
  variant_sets_count: number;
  generations_completed: number;
  exports_count: number;
  avg_keep_rate: number | null;
  total_llm_calls: number;
}

export interface SubjectMetricRow {
  subject_slug: string;
  method_family: string;
  generations_total: number;
  generations_ok: number;
  generations_partial: number;
  generations_failed: number;
  repair_total: number;
  judge_disagreements: number;
  json_validation_failures: number;
  manual_edits: number;
  success_rate: number | null;
}

export interface SubjectMetricsResponse {
  rows: SubjectMetricRow[];
}

export const stats = {
  summary: () => apiGet<StatsSummary>("/stats/summary"),
  subjectMetrics: () =>
    apiGet<SubjectMetricsResponse>("/stats/subject-metrics"),
};

export interface AssignmentWarnings {
  variants_repeat: boolean;
  unused_variants: boolean;
  active_count: number;
  variant_count: number;
}

export interface AssignmentRow {
  id: number;
  member_id: number;
  display_name: string;
  variant_id: number;
  variant_index: number;
  on_site: boolean;
  remote: boolean;
}

export interface VariantSetAssignment {
  id: number;
  variant_set_id: number;
  class_id: number;
  class_name: string;
  algorithm: string;
  seed: string;
  warnings: AssignmentWarnings;
  rows: AssignmentRow[];
}

export interface CreateAssignmentRequest {
  class_id: number;
  members?: { member_id: number; on_site: boolean; remote: boolean }[];
  seed?: string;
}

export const assignments = {
  create: (variantSetId: number, body: CreateAssignmentRequest) =>
    apiPost<VariantSetAssignment>(`/variant_sets/${variantSetId}/assignments`, body),
  latest: (variantSetId: number) =>
    apiGet<VariantSetAssignment | null>(
      `/variant_sets/${variantSetId}/assignments/latest`
    ),
  shuffle: (variantSetId: number, assignmentId: number) =>
    apiPost<VariantSetAssignment>(
      `/variant_sets/${variantSetId}/assignments/${assignmentId}/shuffle`,
      {}
    ),
  exportPdf: (
    variantSetId: number,
    assignmentId: number,
    mode: "handouts" | "answer_key",
    opts?: { show_variant_number?: boolean }
  ): string => {
    const params = new URLSearchParams({ mode });
    if (opts?.show_variant_number === false) {
      params.set("show_variant_number", "false");
    } else if (opts?.show_variant_number === true) {
      params.set("show_variant_number", "true");
    }
    return `${BASE}/variant_sets/${variantSetId}/assignments/${assignmentId}/export?${params}`;
  },
};

export const variantSets = {
  create: (body: CreateVariantSetRequest) =>
    apiPost<CreateVariantSetResponse>("/variant_sets", body),
  get: (id: number) => apiGet<VariantSet>(`/variant_sets/${id}`),
  latestForTask: (taskId: number) =>
    apiGet<VariantSet | null>(`/variant_sets/by_task/${taskId}/latest`),
  regenerate: (variantSetId: number, variantIdx: number) =>
    apiPost<RegenerateResponse>(
      `/variant_sets/${variantSetId}/variants/${variantIdx}/regenerate`
    ),
  deleteVariant: (variantSetId: number, variantIdx: number) =>
    apiDelete<void>(
      `/variant_sets/${variantSetId}/variants/${variantIdx}`
    ),
  rollback: (variantSetId: number, variantIdx: number, eventId: number) =>
    apiPost<VariantPayload>(
      `/variant_sets/${variantSetId}/variants/${variantIdx}/rollback`,
      { event_id: eventId }
    ),
  patchContent: (
    variantSetId: number,
    variantIdx: number,
    body: { content?: string; content_html?: string; answer?: string }
  ) =>
    apiPatch<VariantPayload>(
      `/variant_sets/${variantSetId}/variants/${variantIdx}`,
      body
    ),
  refine: (variantSetId: number, variantIdx: number, instruction: string) =>
    apiPost<VariantPayload>(
      `/variant_sets/${variantSetId}/variants/${variantIdx}/refine`,
      { instruction }
    ),
  methodicalCheck: (
    variantSetId: number,
    body: { material_ids?: number[]; auto?: boolean; fixture_id?: string }
  ) =>
    apiPost<MethodicalAdvice>(
      `/variant_sets/${variantSetId}/methodical-check`,
      body
    ),
  exportPdf: (
    variantSetId: number,
    opts?: {
      layout?: "handout" | "compact";
      include_answers?: boolean;
      variant_idx?: number;
      answers_only?: boolean;
      show_variant_number?: boolean;
    }
  ): string => {
    const params = new URLSearchParams();
    if (opts?.layout) params.set("layout", opts.layout);
    if (opts?.include_answers === false) params.set("include_answers", "false");
    if (opts?.variant_idx !== undefined) {
      params.set("variant_idx", String(opts.variant_idx));
    }
    if (opts?.answers_only) params.set("answers_only", "true");
    if (opts?.show_variant_number === false) {
      params.set("show_variant_number", "false");
    } else if (opts?.show_variant_number === true) {
      params.set("show_variant_number", "true");
    }
    const qs = params.toString();
    return `${BASE}/exports/${variantSetId}/pdf${qs ? `?${qs}` : ""}`;
  },
  exportDocx: (
    variantSetId: number,
    opts?: {
      layout?: "handout" | "compact";
      include_answers?: boolean;
      show_variant_number?: boolean;
    }
  ): string => {
    const params = new URLSearchParams();
    if (opts?.layout) params.set("layout", opts.layout);
    if (opts?.include_answers === false) params.set("include_answers", "false");
    if (opts?.show_variant_number === false) {
      params.set("show_variant_number", "false");
    } else if (opts?.show_variant_number === true) {
      params.set("show_variant_number", "true");
    }
    const qs = params.toString();
    return `${BASE}/exports/${variantSetId}/docx${qs ? `?${qs}` : ""}`;
  },
  exportZip: (
    variantSetId: number,
    opts?: { include_answers?: boolean; show_variant_number?: boolean }
  ): string => {
    const params = new URLSearchParams();
    if (opts?.include_answers) params.set("include_answers", "true");
    if (opts?.show_variant_number === false) {
      params.set("show_variant_number", "false");
    } else if (opts?.show_variant_number === true) {
      params.set("show_variant_number", "true");
    }
    const qs = params.toString();
    return `${BASE}/exports/${variantSetId}/zip${qs ? `?${qs}` : ""}`;
  },
};

export interface CreateShareLinkResponse {
  slug: string;
  url: string;
  expires_at: string | null;
}

export interface PublicShareVariant {
  idx: number;
  content: string;
  content_html?: string | null;
}

export interface PublicShareCard {
  kind: "variant_card";
  title: string;
  subject: string;
  variant_index: number;
  /** False for student links — UI must not show variant number. */
  show_variant_number: boolean;
  student_label: string | null;
  content: string;
  content_html?: string | null;
  view_count: number;
}

export interface PublicShareLegacy {
  kind: "variant_set_legacy";
  title: string;
  subject: string;
  variants: PublicShareVariant[];
  view_count: number;
  deprecated_notice: string;
}

export type PublicShare = PublicShareCard | PublicShareLegacy;

export function isPublicShareCard(
  data: PublicShare
): data is PublicShareCard {
  return data.kind === "variant_card";
}

export const share = {
  createForVariant: (variantId: number) =>
    apiPost<CreateShareLinkResponse>(`/variants/${variantId}/share_links`, {}),
  createForAssignmentRow: (rowId: number) =>
    apiPost<CreateShareLinkResponse>(`/assignment_rows/${rowId}/share_links`, {}),
  getPublic: (slug: string) => apiGet<PublicShare>(`/share/${slug}`),
  /** Public handout exports — no auth (student share page). */
  pdfPath: (slug: string) => `/api/share/${slug}/pdf`,
  docxPath: (slug: string) => `/api/share/${slug}/docx`,
};

export interface ClassSummary {
  id: number;
  name: string;
  member_count: number;
  created_at: string;
  updated_at: string;
}

export interface SchoolClass {
  id: number;
  name: string;
  created_at: string;
  updated_at: string;
}

export interface ClassMember {
  id: number;
  display_name: string;
  sort_order: number;
}

export interface ImportMembersResult {
  names: string[];
  count: number;
  applied: boolean;
  members?: ClassMember[];
}

export const classes = {
  list: () => apiGet<ClassSummary[]>("/classes"),
  create: (name: string) => apiPost<SchoolClass>("/classes", { name }),
  update: (id: number, name: string) =>
    apiPatch<SchoolClass>(`/classes/${id}`, { name }),
  delete: (id: number) => apiDelete<void>(`/classes/${id}`),
  listMembers: (id: number) => apiGet<ClassMember[]>(`/classes/${id}/members`),
  replaceMembers: (id: number, members: { display_name: string }[]) =>
    apiPut<ClassMember[]>(`/classes/${id}/members`, { members }),
  importMembers: (id: number, text: string, apply: boolean) =>
    apiPost<ImportMembersResult>(`/classes/${id}/members/import`, {
      text,
      apply,
    }),
  importMembersDocx: async (
    id: number,
    file: File,
    apply: boolean
  ): Promise<ImportMembersResult> => {
    const form = new FormData();
    form.append("file", file);
    const token =
      typeof window !== "undefined"
        ? window.localStorage.getItem("tf_access_token")
        : null;
    const res = await fetch(
      `${BASE}/classes/${id}/members/import-docx?apply=${apply ? "true" : "false"}`,
      {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
      }
    );
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(
        res.status,
        body,
        (body as { detail?: string }).detail ?? res.statusText
      );
    }
    return res.json() as Promise<ImportMembersResult>;
  },
};

export interface LibraryListParams {
  q?: string;
  subject?: string;
  tag?: string;
}

export const library = {
  list: (params?: LibraryListParams) => {
    const search = new URLSearchParams();
    if (params?.q?.trim()) search.set("q", params.q.trim());
    if (params?.subject?.trim()) search.set("subject", params.subject.trim());
    if (params?.tag?.trim()) search.set("tag", params.tag.trim());
    const qs = search.toString();
    return apiGet<Task[]>(`/library${qs ? `?${qs}` : ""}`);
  },
  setPinned: (taskId: number, pinned: boolean) =>
    apiPatch<Task>(`/library/${taskId}/pin`, { pinned }),
};

export const generationJobs = {
  get: (id: number) => apiGet<GenerationJob>(`/generation_jobs/${id}`),
};

/** Subscribe to job progress via SSE (Authorization header supported). */
export function isDraftVariant(
  judges: VariantJudgeResults | null | undefined
): boolean {
  return Boolean(judges && (judges as { draft?: boolean }).draft === true);
}

export function variantSetExportReady(variantSet: VariantSet): boolean {
  if (variantSet.status !== "ok" && variantSet.status !== "partial") {
    return false;
  }
  return !variantSet.variants.some((v) => isDraftVariant(v.judge_results_json));
}

export function subscribeJobStream(
  jobId: number,
  handlers: {
    onStep: (label: string) => void;
    onVariantsDraft?: (payload: { variant_set_id: number }) => void;
    onDone: (payload: {
      status: string;
      variant_set_id: number;
      error_detail?: string | null;
    }) => void;
    onError: (message: string) => void;
  }
): () => void {
  const controller = new AbortController();

  void (async () => {
    try {
      const res = await fetch(`${BASE}/generation_jobs/${jobId}/stream`, {
        headers: {
          Accept: "text/event-stream",
          ...authHeaders(),
        },
        signal: controller.signal,
      });
      if (!res.ok || !res.body) {
        handlers.onError(`HTTP ${res.status}`);
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let eventName = "message";
      let dataLines: string[] = [];

      const flush = () => {
        const data = dataLines.join("\n");
        if (eventName === "step") {
          try {
            handlers.onStep(JSON.parse(data) as string);
          } catch {
            handlers.onStep(data);
          }
        } else if (eventName === "variants_draft") {
          handlers.onVariantsDraft?.(
            JSON.parse(data) as { variant_set_id: number }
          );
        } else if (eventName === "done") {
          handlers.onDone(JSON.parse(data) as {
            status: string;
            variant_set_id: number;
            error_detail?: string | null;
          });
        } else if (eventName === "error" || eventName === "timeout") {
          handlers.onError(data);
        }
        eventName = "message";
        dataLines = [];
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (line.startsWith("event:")) {
            flush();
            eventName = line.slice(6).trim();
          } else if (line.startsWith("data:")) {
            dataLines.push(line.slice(5).trim());
          } else if (line === "") {
            flush();
          }
        }
      }
      flush();
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        handlers.onError("Не удалось подключиться к потоку прогресса");
      }
    }
  })();

  return () => controller.abort();
}
