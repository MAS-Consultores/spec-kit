// Lanza el CLI de Playwright con cwd fijo en la carpeta e2e/, sin depender del cwd del shell.
// Evita el problema de PowerShell + rutas UNC (\\wsl.localhost\...) donde npm cae en C:\Windows.
const { spawnSync } = require("child_process");
const path = require("path");
const root = path.join(__dirname, "..");
const cli = path.join(root, "node_modules", "@playwright", "test", "cli.js");
const args = process.argv.slice(2);
const st = spawnSync(process.execPath, [cli, ...args], { stdio: "inherit", cwd: root, env: process.env });
process.exit(st.status === null ? 1 : st.status);
