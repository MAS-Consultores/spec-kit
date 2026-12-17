// Clean-code gate for nestjs-react. Same rules as `pnpm lint` (eslint.config.js:
// sonarjs, complexity, size, module layout), applied to the changed files only.
// One rule source: change eslint.config.js, not this file.
// The gate does not run oxlint, so ESLint keeps the rules oxlint owns.
process.env[["HARNESS", "ESLINT", "FULL"].join("_")] = "1";
const { default: config } = await import("./eslint.config.js");
export default config;
