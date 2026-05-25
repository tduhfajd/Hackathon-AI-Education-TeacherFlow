import type { PublicConfig } from "@/lib/api-client";

/** Safe fallback when GET /config/public fails — must not widen rollout. */
export const FAIL_CLOSED_PUBLIC_CONFIG: PublicConfig = {
  subject_catalog_enabled: false,
  subjects_all_enabled: false,
  demo_subject_slugs: ["english", "math"],
  validated_method_families: ["language_foreign", "math"],
};
