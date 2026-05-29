import { engineeringSpeedSection } from "@/lib/zakazchik/sections/engineering-speed";
import { methodologySection } from "@/lib/zakazchik/sections/methodology";
import { pipelineSection } from "@/lib/zakazchik/sections/pipeline";
import { organizersLimitsSection } from "@/lib/zakazchik/sections/organizers-limits";
import { perspectiveScaleSection } from "@/lib/zakazchik/sections/perspective-scale";
import { problemValueSection } from "@/lib/zakazchik/sections/problem-value";
import { researchEvidenceSection } from "@/lib/zakazchik/sections/research-evidence";
import { solutionDemoSection } from "@/lib/zakazchik/sections/solution-demo";
import { keyPointsSection } from "@/lib/zakazchik/sections/key-points";
import { methodicalMaterialsSection } from "@/lib/zakazchik/sections/methodical-materials";
import { materialsHubSection } from "@/lib/zakazchik/sections/materials/index";
import { matMethodologySection } from "@/lib/zakazchik/sections/materials/mat-methodology";
import { matProductionSection } from "@/lib/zakazchik/sections/materials/mat-production";
import { matPrototypeSection } from "@/lib/zakazchik/sections/materials/mat-prototype";
import { matResearchSection } from "@/lib/zakazchik/sections/materials/mat-research";
import { matResourcesSection } from "@/lib/zakazchik/sections/materials/mat-resources";
import { matRoadmapSection } from "@/lib/zakazchik/sections/materials/mat-roadmap";
import { techStackSection } from "@/lib/zakazchik/sections/tech-stack";
import type { ZakazchikSection, ZakazchikSectionMeta } from "@/lib/zakazchik/types";

export const ZAKAZCHIK_SECTIONS: ZakazchikSection[] = [
  problemValueSection,
  researchEvidenceSection,
  solutionDemoSection,
  methodicalMaterialsSection,
  methodologySection,
  pipelineSection,
  engineeringSpeedSection,
  techStackSection,
  organizersLimitsSection,
  perspectiveScaleSection,
  materialsHubSection,
  matPrototypeSection,
  matResearchSection,
  matMethodologySection,
  matRoadmapSection,
  matResourcesSection,
  matProductionSection,
  keyPointsSection,
].sort((a, b) => a.meta.order - b.meta.order);

export const ZAKAZCHIK_ARTICLES: ZakazchikSectionMeta[] = ZAKAZCHIK_SECTIONS.map(
  (s) => s.meta,
);

export const ZAKAZCHIK_BY_SLUG: Record<string, ZakazchikSection> =
  Object.fromEntries(ZAKAZCHIK_SECTIONS.map((s) => [s.meta.slug, s]));

export const ZAKAZCHIK_SLUGS = ZAKAZCHIK_ARTICLES.map((a) => a.slug);

/** Slugs of full articles under «Материалы» (excludes hub). */
export const ZAKAZCHIK_MATERIALS_ARTICLE_SLUGS = [
  "mat-prototype",
  "mat-research",
  "mat-methodology",
  "mat-roadmap",
  "mat-resources",
  "mat-production",
] as const;
