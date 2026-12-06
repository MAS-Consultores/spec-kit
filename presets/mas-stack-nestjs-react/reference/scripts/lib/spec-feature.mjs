/**
 * Feature name recorded by the harness.
 * Order: SPEC_FEATURE, a Spec Kit branch prefix `NNN-nombre`, the `specs/NNN-nombre/`
 * directory touched in the diff, then `skeleton`.
 */

export const FALLBACK_FEATURE = "skeleton";
const BRANCH_PREFIX = /(?:^|\/)(\d{3,}-[a-z0-9-]+)/i;
const SPEC_DIR = /^specs\/(\d{3,}-[a-z0-9-]+)\//i;

export function featureFromBranch(ref) {
  const name = String(ref ?? "").replace(/^refs\/heads\//, "");
  const match = name.match(BRANCH_PREFIX);
  return match ? match[1] : "";
}

export function featureFromPaths(paths) {
  for (const path of paths) {
    const match = String(path).replaceAll("\\", "/").match(SPEC_DIR);
    if (match) return match[1];
  }
  return "";
}

export function resolveSpecFeature({ explicit = "", branch = "", paths = [] } = {}) {
  if (explicit) return explicit;
  return featureFromBranch(branch) || featureFromPaths(paths) || FALLBACK_FEATURE;
}
