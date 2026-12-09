import * as fs from 'fs';
import * as path from 'path';
import { test as base } from '@playwright/test';

/**
 * Resuelve la ruta de un storageState generado por auth.spec.ts.
 * Devuelve undefined si no existe (los tests pueden hacer test.skip en ese caso).
 */
export function storageStatePath(filename = 'storageState.json', envVar = 'PW_STORAGE_STATE'): string | undefined {
  const fromEnv = process.env[envVar];
  if (fromEnv && fs.existsSync(fromEnv)) {
    return fromEnv;
  }
  const fallback = path.resolve(__dirname, '..', filename);
  return fs.existsSync(fallback) ? fallback : undefined;
}

/**
 * `test` ya configurado con la sesión del usuario estándar (storageState.json).
 * Uso: import { authedTest as test, expect } from './helpers';
 */
export const authedTest = base.extend({
  storageState: async ({}, use) => {
    await use(storageStatePath() ?? { cookies: [], origins: [] });
  },
});

export { expect } from '@playwright/test';
