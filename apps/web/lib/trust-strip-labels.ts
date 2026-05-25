/** Labels for methodology trust strip (policy + beta). */

export const DEMO_POLICY_NAMES = new Set(["math", "english"]);

export function formatPolicyBadge(
  policyName: string,
  policyVersion: string
): { label: string; title: string } {
  if (DEMO_POLICY_NAMES.has(policyName)) {
    return {
      label: `policy v${policyVersion}`,
      title: `Версия policy (${policyName}), под которой создавался этот набор.`,
    };
  }
  return {
    label: `${policyName} v${policyVersion}`,
    title:
      `Пороги сложности из family-policy «${policyName}» (fallback каталога), ` +
      `не из demo math/english. policy_name=${policyName}.`,
  };
}

export function isBetaSubjectSlug(subjectSlug: string | undefined): boolean {
  if (!subjectSlug) return false;
  return subjectSlug !== "math" && subjectSlug !== "english";
}
