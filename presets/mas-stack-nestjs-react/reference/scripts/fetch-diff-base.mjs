/**
 * Makes the diff base reachable before the public-API, coverage and size gates.
 * Pull requests fetch `origin/$GITHUB_BASE_REF`. Every run also fetches `testing`.
 * A push with a real `GITHUB_EVENT_BEFORE` checks that SHA and fetches it when missing.
 *
 *   node scripts/fetch-diff-base.mjs
 */
import { execFileSync } from "node:child_process";
import { INTEGRATION_REF, isUsableBefore } from "./lib/diff-base.mjs";

const INTEGRATION_BRANCH = INTEGRATION_REF.slice("origin/".length);

function git(args) {
  execFileSync("git", args, { stdio: "inherit" });
}

function gitOk(args) {
  try {
    execFileSync("git", args, { stdio: ["ignore", "pipe", "pipe"] });
    return true;
  } catch {
    return false;
  }
}

const event = process.env.GITHUB_EVENT_NAME ?? "";
const baseRef = process.env.GITHUB_BASE_REF ?? "";
if (event === "pull_request") {
  if (!baseRef) {
    console.error("pull_request sin GITHUB_BASE_REF");
    process.exit(1);
  }
  git(["fetch", "origin", baseRef]);
}

if (!gitOk(["fetch", "origin", INTEGRATION_BRANCH])) {
  console.error(`no se pudo traer origin/${INTEGRATION_BRANCH}; el gate sigue y falla si no hay otra base`);
}

const before = process.env.GITHUB_EVENT_BEFORE ?? "";
if (event === "push" && isUsableBefore(before) && !gitOk(["cat-file", "-e", `${before}^{commit}`])) {
  if (!gitOk(["fetch", "origin", before])) {
    console.error(`GITHUB_EVENT_BEFORE ${before} no es alcanzable; se usará ${INTEGRATION_REF} si existe`);
  }
}
