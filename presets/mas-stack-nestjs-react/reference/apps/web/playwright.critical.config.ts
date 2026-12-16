import { defineConfig } from "@playwright/test";
import base from "./playwright.config";

const fixedDate = "2026-01-15";

// Every spec tagged @critical anywhere under e2e/ is collected, with the same
// web servers and global setup as the full suite. testDir "./e2e/critical" ran
// only the template smoke and skipped the features' @critical specs (B5).
export default defineConfig({
  ...base,
  testDir: "./e2e",
  testIgnore: ["**/visual/**"],
  grep: /@critical/,
  retries: 2,
  timeout: 30_000,
  use: {
    ...base.use,
    screenshot: "off",
    video: "off",
    trace: "off",
    timezoneId: "UTC",
    locale: "es-CL",
  },
  metadata: { fixedDate },
});
