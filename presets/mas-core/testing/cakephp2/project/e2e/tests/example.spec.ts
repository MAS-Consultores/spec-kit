import { test, expect } from '@playwright/test';
import { authedTest, storageStatePath } from './helpers';

test.describe('anónimo', () => {
  test('la home responde', async ({ page }) => {
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    await expect(page).not.toHaveTitle(/Fatal error|Parse error/i);
  });
});

authedTest.describe('usuario autenticado', () => {
  // Se evalúa al correr (no al cargar el archivo): en CI el proyecto "setup" genera
  // storageState.json antes. En CI nunca se salta: si falta la sesión, el test falla.
  authedTest.beforeEach(() => {
    authedTest.skip(!process.env.CI && !storageStatePath(), 'Falta storageState.json: ejecuta npm run storage:login');
  });

  authedTest('no queda en login', async ({ page }) => {
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    await expect(page).not.toHaveURL(/\/login/);
  });
});
