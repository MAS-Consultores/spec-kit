/**
 * Merge-base of HEAD and the integration base.
 *
 * Order:
 * 1. `--base`
 * 2. `GITHUB_BASE_REF` (`origin/<ref>` and the ref) — pull requests
 * 3. On `push`, `GITHUB_EVENT_BEFORE` (the previous tip, `github.event.before`)
 *    when it is a real, reachable commit
 * 4. On `push`, if that SHA is missing, all zeros (new branch) or not reachable,
 *    `origin/testing` and then the historical fallbacks
 * 5. `origin/HEAD`, `origin/main`, `origin/master`, `HEAD^`
 *
 * A push to `testing` never selects `origin/master`. No reachable base is a failure
 * (`resolveMergeBase` returns null and callers throw).
 */
import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

export class GitDiffError extends Error {
  constructor(message, stderr = "") {
    super(message);
    this.name = "GitDiffError";
    this.stderr = stderr;
  }
}

export const ZERO_SHA = "0000000000000000000000000000000000000000";
export const INTEGRATION_REF = "origin/testing";
const TESTING_REF = "refs/heads/testing";
const TESTING_BRANCH = "testing";
const PUSH_EVENT = "push";
const HEAD_FALLBACK = "origin/HEAD";
const MAIN_FALLBACK = "origin/main";
const MASTER_FALLBACK = "origin/master";
const PARENT_FALLBACK = "HEAD^";

export function isUsableBefore(value) {
  if (!value) return false;
  if (value === ZERO_SHA) return false;
  return ![...value].every((char) => char === "0");
}

function isPush(env) {
  return (env.GITHUB_EVENT_NAME ?? "") === PUSH_EVENT;
}

function pushToTesting(env) {
  const ref = env.GITHUB_REF ?? "";
  const name = env.GITHUB_REF_NAME ?? "";
  return ref === TESTING_REF || name === TESTING_BRANCH;
}

export function candidateRefs(argv, env) {
  const baseFlag = argv.indexOf("--base");
  const explicit = baseFlag === -1 ? "" : (argv[baseFlag + 1] ?? "");
  const fallback = [];
  const githubBase = env.GITHUB_BASE_REF ?? "";
  if (explicit) fallback.push(explicit);
  if (githubBase) fallback.push(`origin/${githubBase}`, githubBase);
  if (isPush(env)) {
    const before = env.GITHUB_EVENT_BEFORE ?? "";
    if (isUsableBefore(before)) fallback.push(before);
    fallback.push(INTEGRATION_REF);
  }
  fallback.push(HEAD_FALLBACK, MAIN_FALLBACK);
  if (!(isPush(env) && pushToTesting(env))) fallback.push(MASTER_FALLBACK);
  fallback.push(PARENT_FALLBACK);
  return [...new Set(fallback.filter(Boolean))];
}

function git(cwd, args) {
  return execFileSync("git", args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
}

export function resolveMergeBase(cwd, argv = process.argv, env = process.env) {
  for (const ref of candidateRefs(argv, env)) {
    try {
      git(cwd, ["rev-parse", "--verify", "--quiet", `${ref}^{commit}`]);
    } catch {
      continue;
    }
    try {
      return git(cwd, ["merge-base", "HEAD", ref]);
    } catch {
      continue;
    }
  }
  return null;
}

export function diffNames(cwd, ref, filter) {
  try {
    const stdout = execFileSync("git", ["diff", "--name-only", `--diff-filter=${filter}`, ref], {
      cwd,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
    return stdout.split("\n").map((line) => line.trim()).filter(Boolean);
  } catch (error) {
    const stderr = error && typeof error === "object" && "stderr" in error ? String(error.stderr ?? "") : "";
    throw new GitDiffError(`git diff ${ref} falló`, stderr.trim());
  }
}

/** Uncommitted names (`git diff HEAD`) plus names since the PR merge-base. */
export function changedSinceBase(cwd, filter, argv = process.argv, env = process.env) {
  const names = new Set(diffNames(cwd, "HEAD", filter));
  const base = resolveMergeBase(cwd, argv, env);
  if (!base) throw new GitDiffError("sin base para el diff");
  for (const name of diffNames(cwd, base, filter)) names.add(name);
  return names;
}

function gitQuiet(cwd, args) {
  return execFileSync(
    "git",
    ["-c", "user.email=diff-base@invalid.test", "-c", "user.name=diff-base", "-c", "commit.gpgsign=false", ...args],
    { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] },
  ).trim();
}

function assert(condition, message) {
  if (!condition) {
    console.error(message);
    process.exit(1);
  }
}

function commitFile(cwd, name, body) {
  writeFileSync(join(cwd, name), body);
  gitQuiet(cwd, ["add", name]);
  gitQuiet(cwd, ["commit", "-q", "-m", name]);
  return gitQuiet(cwd, ["rev-parse", "HEAD"]);
}

function selfTest() {
  const pullRequest = candidateRefs(["node", "diff-base"], {
    GITHUB_EVENT_NAME: "pull_request",
    GITHUB_BASE_REF: "testing",
  });
  assert(pullRequest[0] === INTEGRATION_REF, `un PR tiene que empezar por ${INTEGRATION_REF}`);

  const dead = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  const pushBefore = candidateRefs(["node", "diff-base"], {
    GITHUB_EVENT_NAME: PUSH_EVENT,
    GITHUB_REF: TESTING_REF,
    GITHUB_REF_NAME: TESTING_BRANCH,
    GITHUB_EVENT_BEFORE: dead,
  });
  assert(pushBefore[0] === dead, "un push con before válido lo pone primero");
  assert(pushBefore[1] === INTEGRATION_REF, "después del before va origin/testing");
  assert(!pushBefore.includes(MASTER_FALLBACK), "un push a testing no puede listar origin/master");

  const pushZeros = candidateRefs(["node", "diff-base"], {
    GITHUB_EVENT_NAME: PUSH_EVENT,
    GITHUB_REF: TESTING_REF,
    GITHUB_EVENT_BEFORE: ZERO_SHA,
  });
  assert(pushZeros[0] === INTEGRATION_REF, "before en ceros usa origin/testing");
  assert(!pushZeros.includes(ZERO_SHA), "el SHA en ceros no es una base");
  assert(!pushZeros.includes(MASTER_FALLBACK), "before en ceros tampoco elige master");

  const idle = candidateRefs(["node", "diff-base"], {});
  assert(idle[0] === HEAD_FALLBACK, "sin evento se mantiene origin/HEAD");
  assert(!idle.includes(INTEGRATION_REF), "sin push no se inserta origin/testing");

  const root = mkdtempSync(join(tmpdir(), "diff-base-"));
  try {
    gitQuiet(root, ["init", "-q", "-b", "master"]);
    const masterSha = commitFile(root, "a.txt", "master\n");
    gitQuiet(root, ["update-ref", "refs/remotes/origin/master", masterSha]);
    gitQuiet(root, ["update-ref", "refs/remotes/origin/HEAD", masterSha]);
    gitQuiet(root, ["checkout", "-q", "-b", "testing"]);
    const testingSha = commitFile(root, "b.txt", "testing\n");
    gitQuiet(root, ["update-ref", "refs/remotes/origin/testing", testingSha]);
    commitFile(root, "c.txt", "tip\n");

    const fromBefore = resolveMergeBase(root, ["node", "diff-base"], {
      GITHUB_EVENT_NAME: PUSH_EVENT,
      GITHUB_REF: TESTING_REF,
      GITHUB_REF_NAME: TESTING_BRANCH,
      GITHUB_EVENT_BEFORE: testingSha,
    });
    assert(fromBefore === testingSha, "el before válido es la base del push");

    const fromZeros = resolveMergeBase(root, ["node", "diff-base"], {
      GITHUB_EVENT_NAME: PUSH_EVENT,
      GITHUB_REF: TESTING_REF,
      GITHUB_EVENT_BEFORE: ZERO_SHA,
    });
    assert(fromZeros === testingSha, "before en ceros cae en origin/testing");
    assert(fromZeros !== masterSha, "before en ceros no puede ser master");

    const unreachable = resolveMergeBase(root, ["node", "diff-base"], {
      GITHUB_EVENT_NAME: PUSH_EVENT,
      GITHUB_REF: TESTING_REF,
      GITHUB_EVENT_BEFORE: dead,
    });
    assert(unreachable === testingSha, "un before inalcanzable cae en origin/testing");
    assert(unreachable !== masterSha, "un before inalcanzable no puede ser master");

    const fromPr = resolveMergeBase(root, ["node", "diff-base"], {
      GITHUB_EVENT_NAME: "pull_request",
      GITHUB_BASE_REF: "testing",
    });
    assert(fromPr === testingSha, "el PR usa GITHUB_BASE_REF");
    assert(fromPr !== masterSha, "el PR no usa master si la base es testing");

    const orphan = mkdtempSync(join(tmpdir(), "diff-base-empty-"));
    try {
      gitQuiet(orphan, ["init", "-q", "-b", "testing"]);
      commitFile(orphan, "only.txt", "root\n");
      const missing = resolveMergeBase(orphan, ["node", "diff-base"], {
        GITHUB_EVENT_NAME: PUSH_EVENT,
        GITHUB_REF: TESTING_REF,
        GITHUB_EVENT_BEFORE: ZERO_SHA,
      });
      assert(missing === null, "sin base alcanzable el resultado es null");
    } finally {
      rmSync(orphan, { recursive: true, force: true });
    }
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
  process.stdout.write("diff-base self-test ok\n");
}

const invokedDirectly = process.argv[1] && process.argv[1].endsWith("diff-base.mjs");
if (invokedDirectly && process.argv.includes("--self-test")) selfTest();
