import { test, expect } from '@playwright/test';
import { authedTest, storageStatePath } from './helpers';

/**
 * Spec de ejemplo. Dos patrones:
 *   1) Anónimo: `test` normal, sin sesión.
 *   2) Autenticado: `authedTest` carga storageState.json (generado por auth.spec.ts).
 *
 * Reemplaza las rutas /my/ y el curso PW101 por las pantallas de tu proyecto.
 * Consejo: en Moodle `networkidle` casi nunca llega; usa `domcontentloaded` y espera
 * un selector concreto (data-testid, h1, id de core).
 */

test.describe('anónimo', () => {
  test('el dashboard exige login', async ({ page }) => {
    await page.goto('/my/', { waitUntil: 'domcontentloaded' });
    await expect(page).toHaveURL(/\/login\/index\.php/);
    await expect(page.locator('#loginbtn')).toBeVisible();
  });
});

authedTest.describe('estudiante autenticado', () => {
  // Se evalúa al correr (no al cargar el archivo): en CI el proyecto "setup" genera
  // storageState.json antes. En CI nunca se salta: si falta la sesión, el test falla.
  authedTest.beforeEach(() => {
    authedTest.skip(!process.env.CI && !storageStatePath(), 'Falta storageState.json: ejecuta npm run storage:login');
  });

  authedTest('ve su dashboard', async ({ page }) => {
    await page.goto('/my/', { waitUntil: 'domcontentloaded' });
    await expect(page).not.toHaveURL(/\/login\/index\.php/);
    await expect(page.locator('#page-my-index')).toHaveCount(1);
  });

  authedTest('ve el curso en el que está matriculado', async ({ page }) => {
    // El curso PW101 lo crea .github/scripts/create-playwright-users.php.
    // course/view.php?name= existe en Moodle 3.11 y 5.x (/my/courses.php no existe en 3.11).
    // Sin matrícula Moodle redirige a enrol/index.php. getByText suelto choca con el modo
    // estricto en 5.x (el nombre del curso aparece en 9 nodos ocultos y visibles).
    await page.goto('/course/view.php?name=PW101', { waitUntil: 'domcontentloaded' });
    await expect(page).not.toHaveURL(/\/enrol\/index\.php/);
    await expect(page.getByRole('heading', { name: 'Curso Playwright 101' }).first()).toBeVisible({ timeout: 15_000 });
  });
});
