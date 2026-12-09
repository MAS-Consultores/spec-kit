import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

export default function globalSetup(): void {
  const seed = process.env["SEED_DATABASE_URL"];
  if (seed === undefined || seed.length === 0) {
    throw new Error("SEED_DATABASE_URL is required for Playwright global setup");
  }
  execFileSync("node", ["scripts/truncate-e2e.mjs"], {
    cwd: fileURLToPath(new URL("../../..", import.meta.url)),
    stdio: "inherit",
    env: process.env,
  });
  execFileSync("pnpm", ["--filter", "@demo/api", "exec", "prisma", "db", "seed"], {
    cwd: fileURLToPath(new URL("../../..", import.meta.url)),
    stdio: "inherit",
    env: { ...process.env, DATABASE_URL: `${seed}_not_the_e2e_database` },
  });
}
