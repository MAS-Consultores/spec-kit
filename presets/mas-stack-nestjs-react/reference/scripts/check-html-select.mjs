/**
 * D28-33: cheerio selectors, juice inline styles, and css-select must work
 * against the installed lockfile. Compiling MJML alone does not exercise them.
 */
import { createRequire } from "node:module";
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const pnpmDir = join(root, "node_modules/.pnpm");

function installed(prefix) {
  return readdirSync(pnpmDir)
    .filter((name) => name.startsWith(prefix))
    .map((name) => ({
      version: name.slice(prefix.length),
      dir: join(pnpmDir, name, "node_modules", prefix.slice(0, -1)),
    }));
}

function loadFrom(pkgDir) {
  return createRequire(join(pkgDir, "package.json"));
}

function fail(message) {
  console.error(message);
  process.exit(1);
}

const html = "<div><p id=x class=c>Hola</p><p class=c>Mundo</p></div>";

const cheerioPkgs = installed("cheerio@");
if (cheerioPkgs.length === 0) fail("no installed cheerio package");
for (const pkg of cheerioPkgs) {
  try {
    const cheerio = loadFrom(pkg.dir)("cheerio");
    const $ = cheerio.load(html);
    const byId = $("#x").text();
    const byClass = $(".c").length;
    if (byId !== "Hola" || byClass !== 2) {
      fail(`cheerio ${pkg.version} selectors failed: id=${byId} class=${byClass}`);
    }
    console.log(`cheerio ${pkg.version} selectors ok`);
  } catch (error) {
    fail(`cheerio ${pkg.version} selectors failed: ${error instanceof Error ? error.message : error}`);
  }
}

const juicePkgs = installed("juice@");
if (juicePkgs.length === 0) fail("no installed juice package");
for (const pkg of juicePkgs) {
  try {
    const juice = loadFrom(pkg.dir)("juice");
    const out = juice(
      "<html><head><style>p{color:red}</style></head><body><p id=x>Hola</p></body></html>",
    );
    if (!/color:\s*red/.test(out) || !out.includes("Hola")) {
      fail(`juice ${pkg.version} did not inline styles: ${out}`);
    }
    console.log(`juice ${pkg.version} inline ok`);
  } catch (error) {
    fail(`juice ${pkg.version} inline failed: ${error instanceof Error ? error.message : error}`);
  }
}

const selectPkgs = installed("css-select@");
if (selectPkgs.length === 0) fail("no installed css-select package");
const parserReq = loadFrom(cheerioPkgs[cheerioPkgs.length - 1].dir);
const { parseDocument } = parserReq("htmlparser2");
for (const pkg of selectPkgs) {
  try {
    const { selectAll } = loadFrom(pkg.dir)("css-select");
    const found = selectAll("#x", parseDocument("<p id=x class=c>Hola</p>"));
    if (found.length !== 1) {
      fail(`css-select ${pkg.version} found ${found.length} nodes`);
    }
    console.log(`css-select ${pkg.version} select ok`);
  } catch (error) {
    fail(`css-select ${pkg.version} select failed: ${error instanceof Error ? error.message : error}`);
  }
}
