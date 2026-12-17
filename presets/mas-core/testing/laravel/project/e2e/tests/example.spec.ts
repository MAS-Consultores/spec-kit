import { test, expect } from '@playwright/test';
import { authedTest, storageStatePath } from './helpers';

/**
 * Spec de ejemplo. Reemplazá rutas y aserciones por las de tu app.
 * Consejo: preferí data-testid; evitá networkidle en páginas con websockets/polling.
 */

test.describe('anónimo', () => {
  test('la home responde', async ({ page }) => {
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    await expect(page).not.toHaveTitle(/Error|Exception/i);
  });
});

authedTest.describe('usuario autenticado', () => {
  // Se evalúa al correr (no al cargar el archivo): en CI el proyecto "setup" genera
  // storageState.json antes. En CI nunca se salta: si falta la sesión, el test falla.
  authedTest.beforeEach(() => {
    authedTest.skip(!process.env.CI && !storageStatePath(), 'Falta storageState.json: ejecuta npm run storage:login');
  });

  authedTest('no queda en /login', async ({ page }) => {
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    await expect(page).not.toHaveURL(/\/login/);
  });
});
