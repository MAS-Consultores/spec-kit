import * as path from 'path';
import { test, type Page } from '@playwright/test';

/**
 * Genera storageState*.json tras hacer login en Moodle.
 *
 * Local (un usuario, el que tú elijas):
 *   PORTAL_BASE_URL=https://localhost PORTAL_TEST_USER=usuario PORTAL_TEST_PASSWORD=clave npm run storage:login
 *   → e2e/storageState.json (o PW_STORAGE_STATE)
 *
 * CI (CI=1): genera un archivo por cuenta de ACCOUNTS. Los usernames deben coincidir con
 * .github/scripts/create-playwright-users.php.
 */
test.use({ ignoreHTTPSErrors: true });

// [etiqueta, username, variable de entorno con la clave, archivo de salida]
const ACCOUNTS = [
  ['estudiante', 'pw_student', 'PORTAL_TEST_PASSWORD', 'storageState.json'],
  ['manager', 'pw_manager', 'PORTAL_TEST_PASSWORD', 'storageState-manager.json'],
  ['administrador del sitio', 'admin', 'PORTAL_ADMIN_PASSWORD', 'storageState-site-admin.json'],
] as const;

async function saveLogin(page: Page, user: string, pass: string, outPath: string): Promise<void> {
  // Ruta relativa: la base es PORTAL_BASE_URL (baseURL de playwright.config.ts).
  // ?saml=off evita la redirección automática a un IdP si el sitio usa auth_saml2.
  await page.goto('/login/index.php?saml=off', { waitUntil: 'domcontentloaded' });

  // Interstitial de certificado de Chromium (sitios locales con https autofirmado).
  const advanced = page.getByRole('button', { name: /Advanced|Opciones avanzadas/i });
  if (await advanced.isVisible().catch(() => false)) {
    await advanced.click();
    await page.getByRole('link', { name: /Proceed to|Continuar a/i }).click();
  }

  // Los ids del formulario de login son de core y no dependen del idioma del sitio.
  await page.locator('#username').fill(user);
  await page.locator('#password').fill(pass);
  await page.locator('#loginbtn').click();

  await page.waitForURL((url) => !url.pathname.includes('/login/index.php'), {
    timeout: 60_000,
  });

  await page.context().storageState({ path: outPath });
}

if (process.env.CI) {
  for (const [label, username, passEnv, filename] of ACCOUNTS) {
    test(`guardar sesión ${label}`, async ({ page }) => {
      const pass = process.env[passEnv];
      if (!pass) {
        throw new Error(`CI requiere ${passEnv} para ${username}.`);
      }
      await saveLogin(page, username, pass, path.resolve(__dirname, '..', filename));
    });
  }
} else {
  test('guardar storageState tras login', async ({ page }) => {
    const user = process.env.PORTAL_TEST_USER;
    const pass = process.env.PORTAL_TEST_PASSWORD;
    if (!user?.trim() || !pass) {
      throw new Error('Define PORTAL_TEST_USER y PORTAL_TEST_PASSWORD para generar storageState.json.');
    }
    const outPath = process.env.PW_STORAGE_STATE || path.resolve(__dirname, '..', 'storageState.json');
    await saveLogin(page, user, pass, outPath);
  });
}
