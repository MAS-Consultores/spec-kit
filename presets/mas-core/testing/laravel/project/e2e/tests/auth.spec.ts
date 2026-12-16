import * as path from 'path';
import { test, type Page } from '@playwright/test';

/**
 * Genera storageState.json tras login (Breeze/Fortify: email + password en /login).
 *
 * Local:
 *   PORTAL_BASE_URL=http://127.0.0.1:8000 \
 *   PORTAL_TEST_EMAIL=user@example.com PORTAL_TEST_PASSWORD=secret \
 *   npm run storage:login
 *
 * CI: usa PORTAL_TEST_EMAIL / PORTAL_TEST_PASSWORD (mismo usuario que create-playwright-users.php).
 * Adapta PORTAL_LOGIN_PATH y los selectores si tu formulario no es el de Breeze.
 */
test.use({ ignoreHTTPSErrors: true });

async function saveLogin(page: Page, email: string, pass: string, outPath: string): Promise<void> {
  // Ruta relativa: la base es PORTAL_BASE_URL (baseURL de playwright.config.ts).
  const loginPath = process.env.PORTAL_LOGIN_PATH || '/login';

  await page.goto(loginPath, { waitUntil: 'domcontentloaded' });

  const emailInput = page.locator('input[name="email"], input#email, input[type="email"]').first();
  const passInput = page.locator('input[name="password"], input#password, input[type="password"]').first();
  await emailInput.fill(email);
  await passInput.fill(pass);
  await page.locator('button[type="submit"], input[type="submit"]').first().click();

  await page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 60_000 });
  await page.context().storageState({ path: outPath });
}

test('guardar storageState tras login', async ({ page }) => {
  const email = process.env.PORTAL_TEST_EMAIL || process.env.PORTAL_TEST_USER;
  const pass = process.env.PORTAL_TEST_PASSWORD;
  if (!email?.trim() || !pass) {
    throw new Error('Define PORTAL_TEST_EMAIL (o PORTAL_TEST_USER) y PORTAL_TEST_PASSWORD.');
  }
  const outPath = process.env.PW_STORAGE_STATE || path.resolve(__dirname, '..', 'storageState.json');
  await saveLogin(page, email, pass, outPath);
});
