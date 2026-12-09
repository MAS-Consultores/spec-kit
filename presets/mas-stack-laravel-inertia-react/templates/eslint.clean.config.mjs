// Front clean-code gate for laravel-inertia-react. Measures changed files only.
// The starter kit front is TSX: the TypeScript parser is required, or every
// .ts/.tsx file is a parse error and the gate measures nothing.
// e2e/ (Playwright tests, helpers, config and scripts) is measured too. A file
// that no block below matches is ignored by ESLint without an error, so every
// JS/TS path the project owns must appear in a `files` list.
import sonarjs from "eslint-plugin-sonarjs";
import tseslint from "typescript-eslint";

const FRONT = "resources/js/**/*.{js,jsx,ts,tsx}";
const E2E = "e2e/**/*.{js,cjs,mjs,ts}";

export default [
  {
    ignores: ["e2e/node_modules/**", "e2e/playwright-report/**", "e2e/test-results/**", "e2e/blob-report/**"],
  },
  {
    files: [FRONT, E2E],
    languageOptions: {
      parser: tseslint.parser,
      parserOptions: { ecmaFeatures: { jsx: true }, sourceType: "module" },
    },
    plugins: { sonarjs },
    rules: {
      "sonarjs/cognitive-complexity": ["error", 15],
      "sonarjs/no-identical-functions": "error",
      "sonarjs/no-duplicated-branches": "error",
      complexity: ["error", 10],
      "max-lines-per-function": ["error", { max: 60, skipBlankLines: true, skipComments: true }],
      "no-magic-numbers": ["error", { ignore: [0, 1, -1], ignoreArrayIndexes: true, ignoreDefaultValues: true }],
      "no-console": "error",
      "no-debugger": "error",
    },
  },
  {
    files: ["**/*.cjs"],
    languageOptions: { parserOptions: { sourceType: "script" } },
  },
  {
    // Tests: a `describe`/`test` callback is long by nature and timeouts or
    // expected counts are data, not magic numbers.
    files: [
      "resources/js/**/*.test.{ts,tsx}",
      "resources/js/**/*.spec.{ts,tsx}",
      "e2e/**/*.spec.ts",
      "e2e/**/*.setup.ts",
    ],
    rules: {
      "max-lines-per-function": "off",
      "no-magic-numbers": "off",
    },
  },
  {
    // Playwright config and helper scripts run in Node and report to the
    // terminal; ports and timeouts there are configuration.
    files: ["e2e/*.config.{js,cjs,mjs,ts}", "e2e/scripts/**/*.{js,cjs,mjs,ts}"],
    rules: {
      "no-console": "off",
      "no-magic-numbers": "off",
    },
  },
];
