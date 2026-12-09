import * as path from 'path';
import { test, type Page } from '@playwright/test';

/**
 * Login CakePHP 2 típico: /users/login con data[User][username|password].
 * Adaptá PORTAL_LOGIN_PATH y selectores a tu Form->create('User').
 */
test.use({ ignoreHTTPSErrors: true });

async function saveLogin(page: Page, user: string, pass: string, outPath: string): Promise<void> {
  // Ruta relativa: la base es PORTAL_BASE_URL (baseURL de playwright.config.ts).
  const loginPath = process.env.PORTAL_LOGIN_PATH || '/users/login';

  await page.goto(loginPath, { waitUntil: 'domcontentloaded' });

  const userInput = page.locator(
    'input[name="data[User][username]"], input[name="username"], input#UserUsername, input[name="data[User][email]"]'
  ).first();
  const passInput = page.locator(
    'input[name="data[User][password]"], input[name="password"], input#UserPassword, input[type="password"]'
  ).first();

  await userInput.fill(user);
  await passInput.fill(pass);
  await page.locator('button[type="submit"], input[type="submit"]').first().click();

  await page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 60_000 });
  await page.context().storageState({ path: outPath });
}

test('guardar storageState tras login', async ({ page }) => {
  const user = process.env.PORTAL_TEST_USER;
  const pass = process.env.PORTAL_TEST_PASSWORD;
  if (!user?.trim() || !pass) {
    throw new Error('Define PORTAL_TEST_USER y PORTAL_TEST_PASSWORD.');
  }
  const outPath = process.env.PW_STORAGE_STATE || path.resolve(__dirname, '..', 'storageState.json');
  await saveLogin(page, user, pass, outPath);
});
