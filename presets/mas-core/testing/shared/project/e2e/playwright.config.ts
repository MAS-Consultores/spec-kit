import * as path from 'path';
import { defineConfig, devices, type ReporterDescription } from '@playwright/test';

/**
 * Configuración Playwright del kit de testing MAS (stack: @@STACK_ID@@).
 *
 * Variables de entorno:
 *   PORTAL_BASE_URL   origen del sitio sin barra final (default @@E2E_BASE_URL@@)
 *   PW_STORAGE_STATE  (opcional) ruta a un storageState.json ya generado
 *   CI                si está definida: reporter JUnit + el proyecto "setup" hace login primero
 *
 * Política MAS: sin screenshots, sin video y sin trace. No cambies estos tres valores
 * ni uses page.screenshot() / toHaveScreenshot(). La revisión visual la hace una persona.
 *
 * outputDir es absoluto respecto a este archivo para que PowerShell sobre rutas UNC
 * (\\wsl.localhost\...) no escriba test-results en C:\Windows.
 */
const baseURL = (process.env.PORTAL_BASE_URL || '@@E2E_BASE_URL@@').replace(/\/$/, '');
const pkgRoot = path.dirname(__filename);
const reporters: ReporterDescription[] = [
  ['list'],
  ['html', { open: 'never', outputFolder: path.join(pkgRoot, 'playwright-report') }],
];
if (process.env.CI) {
  // includeRetries: los tests que pasan solo en el reintento quedan con <flakyFailure> y
  // report.py los avisa como inestables (aviso, no cambia el exit code).
  reporters.push(['junit', { outputFile: path.join(pkgRoot, 'test-results', 'junit.xml'), includeRetries: true }]);
}

export default defineConfig({
  testDir: './tests',
  outputDir: path.join(pkgRoot, 'test-results'),
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: reporters,
  use: {
    baseURL,
    ignoreHTTPSErrors: true,
    screenshot: 'off',
    video: 'off',
    trace: 'off',
  },
  projects: [
    {
      // Genera los storageState*.json. En CI corre siempre antes de "chromium".
      name: 'setup',
      testMatch: /auth\.spec\.ts/,
      // Mismo navegador y user agent que "chromium": CakePHP 2 (Session.checkAgent) y otras
      // apps atan la sesión al user agent; con otro UA el storageState no sirve.
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
      testIgnore: /auth\.spec\.ts/,
      dependencies: process.env.CI ? ['setup'] : [],
    },
  ],
});
