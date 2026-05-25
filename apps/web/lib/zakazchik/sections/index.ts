import { engineeringSpeedSection } from "@/lib/zakazchik/sections/engineering-speed";
import { methodologySection } from "@/lib/zakazchik/sections/methodology";
import { organizersLimitsSection } from "@/lib/zakazchik/sections/organizers-limits";
import { perspectiveScaleSection } from "@/lib/zakazchik/sections/perspective-scale";
import { problemValueSection } from "@/lib/zakazchik/sections/problem-value";
import { researchEvidenceSection } from "@/lib/zakazchik/sections/research-evidence";
import { solutionDemoSection } from "@/lib/zakazchik/sections/solution-demo";
import { keyPointsSection } from "@/lib/zakazchik/sections/key-points";
import { materialsSection } from "@/lib/zakazchik/sections/materials";
import { techStackSection } from "@/lib/zakazchik/sections/tech-stack";
import type { ZakazchikSection, ZakazchikSectionMeta } from "@/lib/zakazchik/types";

export const ZAKAZCHIK_SECTIONS: ZakazchikSection[] = [
  problemValueSection,
  researchEvidenceSection,
  solutionDemoSection,
  methodologySection,
  engineeringSpeedSection,
  techStackSection,
  organizersLimitsSection,
  perspectiveScaleSection,
  materialsSection,
  keyPointsSection,
].sort((a, b) => a.meta.order - b.meta.order);

export const ZAKAZCHIK_ARTICLES: ZakazchikSectionMeta[] = ZAKAZCHIK_SECTIONS.map(
  (s) => s.meta,
);

export const ZAKAZCHIK_BY_SLUG: Record<string, ZakazchikSection> =
  Object.fromEntries(ZAKAZCHIK_SECTIONS.map((s) => [s.meta.slug, s]));

export const ZAKAZCHIK_SLUGS = ZAKAZCHIK_ARTICLES.map((a) => a.slug);
