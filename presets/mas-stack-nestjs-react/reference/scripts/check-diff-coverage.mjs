/**
 * Lines and branches touched by the diff need >= 80% coverage.
 * There is no global threshold. An empty diff passes.
 *
 *   node scripts/check-diff-coverage.mjs --self-test
 *   node scripts/check-diff-coverage.mjs --lcov coverage/lcov.info --diff diff.txt
 */
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { addedLineMap, overrideGitDir, resolveMergeBase } from "./check-diff-quality.mjs";

const DEFAULT_THRESHOLD = 0.8;

const API_SRC = "apps/api/src/";
const WEB_SRC = "apps/web/src/";
const API_LCOV = "apps/api/coverage/lcov.info";
const WEB_LCOV = "apps/web/coverage/lcov.info";
const BRANCH_KEY_FIELDS = 3;
const SKIP_REASON = "sin archivos de API ni web medibles en el diff; se omite la cobertura del diff";

function parseLcov(text) {
  const files = new Map();
  let current = null;
  for (const line of text.split("\n")) {
    if (line.startsWith("SF:")) {
      const name = line.slice(3);
      current = files.get(name);
      if (!current) {
        current = { lines: new Map(), branches: new Map() };
        files.set(name, current);
      }
    } else if (line.startsWith("DA:") && current) {
      const [lineNo, hits] = line.slice(3).split(",");
      const lineNumber = Number(lineNo);
      const previous = current.lines.get(lineNumber) ?? 0;
      const next = Number(hits);
      current.lines.set(lineNumber, previous > next ? previous : next);
    } else if (line.startsWith("BRDA:") && current) {
      const parts = line.slice(5).split(",");
      const taken = parts[3] === "-" ? 0 : Number(parts[3]);
      const key = parts.slice(0, BRANCH_KEY_FIELDS).join(",");
      const seen = current.branches.get(key);
      if (!seen || seen.taken < taken) current.branches.set(key, { line: Number(parts[0]), taken });
    }
  }
  return files;
}

export function isMeasuredSource(file) {
  if (file.includes(".specify/reference") || file.includes("lint-fixtures/")) return false;
  if (file.endsWith(".spec.ts") || file.endsWith(".e2e.ts") || file.endsWith(".test.ts")) return false;
  return file.startsWith(API_SRC) || file.startsWith(WEB_SRC);
}

export function coverageRatio(lcovText, diffText, threshold) {
  if (threshold <= 0) return { ok: true, reason: "umbral apagado" };
  const added = addedLineMap(diffText);
  const lcov = parseLcov(lcovText);
  let lineHit = 0;
  let lineTotal = 0;
  let branchHit = 0;
  let branchTotal = 0;
  for (const [file, lines] of added) {
    if (file.includes(".specify/reference")) continue;
    const product = isMeasuredSource(file);
    const record = [...lcov.entries()].find(([name]) => name.endsWith(file) || file.endsWith(name));
    if (!record) {
      if (product) lineTotal += lines.size;
      continue;
    }
    const data = record[1];
    for (const line of lines) {
      if (!data.lines.has(line)) continue;
      lineTotal += 1;
      if ((data.lines.get(line) ?? 0) > 0) lineHit += 1;
    }
    for (const branch of data.branches.values()) {
      if (!lines.has(branch.line)) continue;
      branchTotal += 1;
      if (branch.taken > 0) branchHit += 1;
    }
  }
  const measured = [...added.keys()].filter((file) => isMeasuredSource(file));
  if (measured.length === 0) {
    return { ok: true, skipped: true, reason: SKIP_REASON, lineRatio: 1, branchRatio: 1, lineHit: 0, lineTotal: 0, branchHit: 0, branchTotal: 0 };
  }
  const lineRatio = lineTotal === 0 ? 1 : lineHit / lineTotal;
  const branchRatio = branchTotal === 0 ? 1 : branchHit / branchTotal;
  const ok = lineRatio + 1e-9 >= threshold && branchRatio + 1e-9 >= threshold;
  return { ok, lineRatio, branchRatio, lineHit, lineTotal, branchHit, branchTotal };
}

export function gateReports(apiText, webText, diffText) {
  const apiEmpty = apiText.trim() === "";
  const webEmpty = webText.trim() === "";
  if (apiEmpty && webEmpty) {
    return { ok: false, reason: "la suite afectada no dejó lcov; no se acepta cobertura cero" };
  }
  return coverageRatio(`${apiText}\n${webText}`, diffText, DEFAULT_THRESHOLD);
}

function selfTest() {
  const lcov = "SF:apps/api/src/pay.ts\nDA:2,1\nDA:3,0\nBRDA:2,0,0,1\nBRDA:2,0,1,0\nend_of_record\n";
  const diff = "diff --git a/apps/api/src/pay.ts b/apps/api/src/pay.ts\n--- a/apps/api/src/pay.ts\n+++ b/apps/api/src/pay.ts\n@@ -1,0 +2,2 @@\n+covered\n+missed\n";
  const failing = coverageRatio(lcov, diff, 0.8);
  const off = coverageRatio(lcov, diff, 0);
  const passing = coverageRatio("SF:apps/api/src/pay.ts\nDA:2,1\nDA:3,2\nBRDA:2,0,0,1\nBRDA:2,0,1,1\nend_of_record\n", diff, 0.8);
  if (failing.ok) {
    console.error("self-test: 50% de líneas nuevas debe fallar el 80%");
    process.exit(1);
  }
  if (!off.ok) {
    console.error("self-test: con el umbral en 0 el mismo diff pasa");
    process.exit(1);
  }
  if (!passing.ok) {
    console.error("self-test: cobertura completa del diff debe pasar");
    process.exit(1);
  }
  const absent = coverageRatio(
    "SF:apps/api/src/other.ts\nDA:1,1\nend_of_record\n",
    "diff --git a/apps/api/src/miss.ts b/apps/api/src/miss.ts\n--- a/apps/api/src/miss.ts\n+++ b/apps/api/src/miss.ts\n@@ -0,0 +1,2 @@\n+export function miss() {\n+  return 1;\n+}\n",
    0.8,
  );
  if (absent.ok || absent.lineTotal < 1) {
    console.error("self-test: un archivo nuevo de la API que no está en el lcov debe contar como descubierto");
    process.exit(1);
  }
  const reference = coverageRatio(
    "",
    "diff --git a/.specify/reference/apps/api/src/miss.ts b/.specify/reference/apps/api/src/miss.ts\n--- a/.specify/reference/apps/api/src/miss.ts\n+++ b/.specify/reference/apps/api/src/miss.ts\n@@ -0,0 +1,2 @@\n+export function miss() {\n+  return 1;\n+}\n",
    0.8,
  );
  if (!reference.ok || reference.lineTotal !== 0) {
    console.error("self-test: .specify/reference no entra en la cobertura");
    process.exit(1);
  }
  const webDiff = [
    "diff --git a/apps/web/src/panel.tsx b/apps/web/src/panel.tsx",
    "--- a/apps/web/src/panel.tsx",
    "+++ b/apps/web/src/panel.tsx",
    "@@ -0,0 +1,2 @@",
    "+export const panel = 1;",
    "+export const ready = 2;",
  ].join("\n");
  const webMissing = coverageRatio("", webDiff, DEFAULT_THRESHOLD);
  if (webMissing.ok || webMissing.lineTotal < 1) {
    console.error("self-test: apps/web/src también exige el 80%");
    process.exit(1);
  }
  const webCovered = coverageRatio(
    "SF:apps/web/src/panel.tsx\nDA:1,1\nDA:2,1\nend_of_record\n",
    webDiff,
    DEFAULT_THRESHOLD,
  );
  if (!webCovered.ok) {
    console.error("self-test: web cubierto debe pasar el 80%");
    process.exit(1);
  }
  const configDiff = "diff --git a/apps/web/vitest.config.ts b/apps/web/vitest.config.ts\n--- a/apps/web/vitest.config.ts\n+++ b/apps/web/vitest.config.ts\n@@ -1,0 +1,1 @@\n+export default {};\n";
  const skipped = coverageRatio("", configDiff, DEFAULT_THRESHOLD);
  if (!skipped.ok || skipped.skipped !== true) {
    console.error("self-test: sin fuentes medibles se omite el gate");
    process.exit(1);
  }
  const renewal = "apps/web/src/session-renewal.ts";
  const shard = (taken) =>
    `SF:${renewal}\nDA:2,${taken}\nBRDA:2,0,0,${taken}\nBRDA:2,0,1,${taken}\nend_of_record\n`;
  const renewalDiff = `diff --git a/${renewal} b/${renewal}\n--- a/${renewal}\n+++ b/${renewal}\n@@ -0,0 +2,1 @@\n+renew\n`;
  const merged = coverageRatio(`${shard(1)}\n${shard(0)}\n`, renewalDiff, DEFAULT_THRESHOLD);
  if (merged.branchHit !== 2 || merged.branchTotal !== 2 || !merged.ok) {
    console.error(`self-test: los shards fusionan BRDA por máximo (${merged.branchHit}/${merged.branchTotal})`);
    process.exit(1);
  }
  console.log("check-diff-coverage self-test ok");
}

function projectRoot() {
  return join(dirname(fileURLToPath(import.meta.url)), "..");
}

function collectDiff() {
  const root = projectRoot();
  const override = overrideGitDir();
  const gitRoot = override
    ? override
    : execFileSync("git", ["rev-parse", "--show-toplevel"], { cwd: root, encoding: "utf8" }).trim();
  const base = resolveMergeBase(gitRoot);
  if (!base) {
    console.error("check-diff-coverage: sin base para el diff");
    process.exit(1);
  }
  try {
    return execFileSync("git", ["diff", "-U0", base], {
      cwd: gitRoot,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
      maxBuffer: 64 * 1024 * 1024,
    });
  } catch (error) {
    console.error(gitDiffFailureText(error));
    process.exit(1);
  }
}

export function gitDiffFailureText(error) {
  const stderr = error && typeof error === "object" && "stderr" in error ? String(error.stderr ?? "") : "";
  const message = error instanceof Error ? error.message : "";
  return ["check-diff-coverage: git diff falló", stderr, message].filter((line) => line.trim()).join("\n");
}

function readReport(root, relativePath) {
  const lcovPath = join(root, relativePath);
  if (!existsSync(lcovPath)) return "";
  return readFileSync(lcovPath, "utf8");
}

function runGate() {
  const root = projectRoot();
  if (process.env.CI_AFFECTED !== "1") {
    execFileSync("pnpm", ["--filter", "@demo/api", "test:coverage"], { cwd: root, stdio: "inherit" });
  }
  const diffPath = join(tmpdir(), "diff-coverage.txt");
  writeFileSync(diffPath, collectDiff());
  const result = gateReports(readReport(root, API_LCOV), readReport(root, WEB_LCOV), readFileSync(diffPath, "utf8"));
  if (result.skipped) {
    console.log(result.reason);
    return;
  }
  if (!result.ok) {
    console.error(result.reason ?? `cobertura del diff por debajo del 80% (líneas ${result.lineHit}/${result.lineTotal}, ramas ${result.branchHit}/${result.branchTotal})`);
    process.exit(1);
  }
  console.log("diff coverage ok");
}

function report(lcovText, diffText) {
  const result = coverageRatio(lcovText, diffText, DEFAULT_THRESHOLD);
  if (result.skipped) {
    console.log(result.reason);
    return;
  }
  if (!result.ok) {
    console.error(
      `cobertura del diff por debajo del 80% (líneas ${result.lineHit}/${result.lineTotal}, ramas ${result.branchHit}/${result.branchTotal})`,
    );
    process.exit(1);
  }
  console.log("diff coverage ok");
}

const invokedDirectly = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (!invokedDirectly) {
  // importado por un test
} else if (process.argv.includes("--self-test")) {
  selfTest();
} else if (process.argv.includes("--gate")) {
  runGate();
} else {
  const lcovFlag = process.argv.indexOf("--lcov");
  const diffFlag = process.argv.indexOf("--diff");
  if (lcovFlag === -1 || diffFlag === -1) {
    console.error("check-diff-coverage: el gate exige --lcov y --diff, o --gate. --self-test no mide el diff del PR.");
    process.exit(1);
  }
  report(readFileSync(process.argv[lcovFlag + 1], "utf8"), readFileSync(process.argv[diffFlag + 1], "utf8"));
}
