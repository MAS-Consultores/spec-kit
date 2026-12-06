/**
 * Junta los lcov.info de los artefactos lcov-* en los dos reportes del gate.
 * El de web no se mezcla con el de la API: el gate lee cada uno.
 *
 *   node scripts/merge-shard-lcov.mjs --shards lcov-shards --root .
 */
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const WEB_SHARD_SUFFIX = "/web/coverage/lcov.info";
const API_LCOV = "apps/api/coverage/lcov.info";
const WEB_LCOV = "apps/web/coverage/lcov.info";
const LCOV_NAME = "lcov.info";
const MIN_SHARD_FILES = 1;

export function isWebShard(filePath) {
  return filePath.replaceAll("\\", "/").endsWith(WEB_SHARD_SUFFIX);
}

function walk(dir) {
  const found = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) found.push(...walk(full));
    else if (entry.name === LCOV_NAME) found.push(full);
  }
  return found;
}

export function mergeShardTree(shardRoot, outRoot) {
  const files = walk(shardRoot).sort();
  if (files.length < MIN_SHARD_FILES) throw new Error("sin lcov de shards");
  const api = [];
  const web = [];
  for (const file of files) {
    const text = readFileSync(file, "utf8");
    if (isWebShard(file)) web.push(text);
    else api.push(text);
  }
  const apiPath = join(outRoot, API_LCOV);
  const webPath = join(outRoot, WEB_LCOV);
  mkdirSync(dirname(apiPath), { recursive: true });
  mkdirSync(dirname(webPath), { recursive: true });
  writeFileSync(apiPath, api.join("\n"), "utf8");
  writeFileSync(webPath, web.join("\n"), "utf8");
  return { apiPath, webPath };
}

function selfTest() {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  const sample = join(root, "apps/web/coverage/lcov.info");
  if (!isWebShard(sample) || isWebShard(join(root, "apps/api/coverage/lcov.info"))) {
    console.error("self-test: el lcov de web se separa del de la API");
    process.exit(1);
  }
  console.log("merge-shard-lcov self-test ok");
}

const invoked = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (invoked && process.argv.includes("--self-test")) {
  selfTest();
} else if (invoked) {
  const shardsFlag = process.argv.indexOf("--shards");
  const rootFlag = process.argv.indexOf("--root");
  if (shardsFlag === -1 || rootFlag === -1) {
    console.error("uso: merge-shard-lcov.mjs --shards dir --root dir");
    process.exit(1);
  }
  mergeShardTree(process.argv[shardsFlag + 1], process.argv[rootFlag + 1]);
}
