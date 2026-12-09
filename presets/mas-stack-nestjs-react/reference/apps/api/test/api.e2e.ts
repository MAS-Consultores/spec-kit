import "reflect-metadata";
import { execFileSync } from "node:child_process";
import { VersioningType } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import type { INestApplication } from "@nestjs/common";
import { PrismaPg } from "@prisma/adapter-pg";
import argon2 from "argon2";
import cookieParser from "cookie-parser";
import pg from "pg";
import request from "supertest";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { PrismaClient } from "../src/generated/prisma/client.js";
import { AppModule } from "../src/app.module.js";
import { headerLines } from "../src/http.js";
import { CSRF_HEADER, sessionCookieNames } from "../src/modules/auth/session-cookies.service.js";
import { fileURLToPath } from "node:url";

process.env["JWT_ACCESS_SECRET"] ??= "test-access-secret-test-access";
process.env["JWT_REFRESH_SECRET"] ??= "test-refresh-secret-test-refresh";
process.env["CSRF_SECRET"] ??= "test-csrf-secret-test-csrf-secret";
process.env["COOKIE_SECURE"] = "true";
process.env["LOGIN_THROTTLE_LIMIT"] = "1000";
process.env["LOGIN_IP_THROTTLE_LIMIT"] = "1000";
process.env["LOGIN_LOCKOUT_THRESHOLD"] = "5";

const actor = "refresh@infra.test";
const lockedActor = "lockout@infra.test";
const password = "rotation-secret";

function cookie(res: request.Response, name: string): string {
  const line = headerLines(res.headers["set-cookie"]).find((item) => item.startsWith(`${name}=`));
  return line?.split(";")[0]?.slice(name.length + 1) ?? "";
}

function server(app: INestApplication): Parameters<typeof request>[0] {
  const value: unknown = app.getHttpServer();
  if (typeof value !== "object" || value === null) {
    throw new Error("HTTP server missing");
  }
  return value as Parameters<typeof request>[0];
}

async function boot(): Promise<INestApplication> {
  const app = await NestFactory.create(AppModule, { logger: ["error"], abortOnError: false });
  app.setGlobalPrefix("api");
  app.enableVersioning({ type: VersioningType.URI, defaultVersion: "1" });
  app.use(cookieParser());
  await app.init();
  return app;
}

function seedClient(): PrismaClient {
  const url = process.env["SEED_DATABASE_URL"];
  if (url === undefined || url.length === 0) {
    throw new Error("SEED_DATABASE_URL is required");
  }
  return new PrismaClient({ adapter: new PrismaPg(new pg.Pool({ connectionString: url })) });
}

async function ensureActor(): Promise<void> {
  const prisma = seedClient();
  const passwordHash = await argon2.hash(password, { type: argon2.argon2id });
  for (const email of [actor, lockedActor]) {
    await prisma.user.upsert({
      where: { email },
      update: { passwordHash, deletedAt: null, failedLoginCount: 0, lockedUntil: null },
      create: { email, passwordHash },
    });
  }
  await prisma.$disconnect();
}

const names = sessionCookieNames(true);
const LOGOUT = "/api/v1/auth/logout";
const LOGIN = "/api/v1/auth/login";
const SEC_FETCH_SITE = "Sec-Fetch-Site";
const WRONG_PASSWORD = "not-the-password";
const COOKIE = "Cookie";
const ME = "/api/v1/auth/me";

function csrfTokenOf(res: request.Response): string {
  const body: unknown = res.body;
  const token: unknown = typeof body === "object" && body !== null ? Reflect.get(body, "csrfToken") : undefined;
  return typeof token === "string" ? token : "";
}

function jar(res: request.Response, ...cookieNames: string[]): string[] {
  return cookieNames.map((name) => `${name}=${cookie(res, name)}`);
}

async function signIn(app: INestApplication): Promise<request.Response> {
  const login = await request(server(app)).post(LOGIN).send({ email: actor, password });
  expect(login.status).toBe(201);
  return login;
}

async function assertRefreshRotation(app: INestApplication): Promise<void> {
  const login = await signIn(app);
  const firstCsrf = csrfTokenOf(login);
  const refresh = await request(server(app))
    .post("/api/v1/auth/refresh")
    .set(COOKIE, jar(login, names.refresh, names.csrf));
  expect(refresh.status).toBe(201);
  const rotated = csrfTokenOf(refresh);
  expect(rotated).not.toBe(firstCsrf);
  const stale = await request(server(app))
    .post(LOGOUT)
    .set(COOKIE, [...jar(refresh, names.access), `${names.csrf}=${cookie(login, names.csrf)}`])
    .set(CSRF_HEADER, firstCsrf);
  expect(stale.status).toBe(403);
  const done = await request(server(app))
    .post(LOGOUT)
    .set(COOKIE, jar(refresh, names.access, names.csrf))
    .set(CSRF_HEADER, rotated);
  expect(done.status).toBe(201);
  const revoked = await request(server(app)).get(ME).set(COOKIE, jar(refresh, names.access));
  expect(revoked.status).toBe(401);
  const reused = await request(server(app)).post("/api/v1/auth/refresh").set(COOKIE, jar(login, names.refresh));
  expect(reused.status).toBe(401);
}

async function assertProductionCookies(app: INestApplication): Promise<void> {
  const login = await signIn(app);
  const lines = headerLines(login.headers["set-cookie"]);
  for (const name of [names.access, names.refresh, names.csrf]) {
    const line = lines.find((item) => item.startsWith(`${name}=`)) ?? "";
    expect(line).toMatch(/; Secure/i);
    expect(line).toMatch(/; HttpOnly/i);
    expect(line).toMatch(/; SameSite=Lax/i);
    expect(line).not.toMatch(/; Domain=/i);
  }
  for (const name of [names.access, names.refresh, names.csrf]) {
    expect(name.startsWith("__Host-")).toBe(true);
    const line = lines.find((item) => item.startsWith(`${name}=`)) ?? "";
    expect(line).toMatch(/; Path=\/(;|$)/i);
  }
  // The pre-mas.7 refresh cookie at /api/v1/auth is expired, so it cannot shadow the new one.
  const legacy = lines.find((item) => item.startsWith("__Secure-refresh_token=")) ?? "";
  expect(legacy).toMatch(/; Path=\/api\/v1\/auth/i);
  expect(legacy).toMatch(/Expires=Thu, 01 Jan 1970/i);
}

async function assertLoginCsrf(app: INestApplication): Promise<void> {
  const crossSite = await request(server(app))
    .post(LOGIN)
    .set(SEC_FETCH_SITE, "cross-site")
    .send({ email: actor, password });
  expect(crossSite.status).toBe(403);
  expect(headerLines(crossSite.headers["set-cookie"]).some((line) => line.startsWith(`${names.access}=`))).toBe(false);
  const sameOrigin = await request(server(app))
    .post(LOGIN)
    .set(SEC_FETCH_SITE, "same-origin")
    .send({ email: actor, password });
  expect(sameOrigin.status).toBe(201);
}

async function attemptLogin(app: INestApplication, email: string, secret: string): Promise<request.Response> {
  return request(server(app)).post(LOGIN).send({ email, password: secret });
}

async function assertAccountLockout(app: INestApplication): Promise<void> {
  for (let i = 0; i < 5; i += 1) {
    expect((await attemptLogin(app, lockedActor, WRONG_PASSWORD)).status).toBe(401);
  }
  const prisma = seedClient();
  const row = await prisma.user.findUnique({ where: { email: lockedActor } });
  await prisma.$disconnect();
  expect(row?.failedLoginCount).toBe(5);
  expect(row?.lockedUntil?.getTime() ?? 0).toBeGreaterThan(Date.now());
  const locked = await attemptLogin(app, lockedActor, password);
  const unknown = await attemptLogin(app, "nobody@infra.test", WRONG_PASSWORD);
  expect(locked.status).toBe(401);
  const unknownBody = unknown.body as { code: string; message: string };
  expect(locked.body).toMatchObject({ code: unknownBody.code, message: unknownBody.message });
  // Another account is not affected, and a success resets its counter.
  expect((await attemptLogin(app, actor, WRONG_PASSWORD)).status).toBe(401);
  expect((await attemptLogin(app, actor, password)).status).toBe(201);
  const again = seedClient();
  const reset = await again.user.findUnique({ where: { email: actor } });
  await again.$disconnect();
  expect(reset?.failedLoginCount).toBe(0);
}

async function assertCsrfDenials(app: INestApplication): Promise<void> {
  const login = await signIn(app);
  const token = csrfTokenOf(login);
  const session = jar(login, names.access, names.csrf);
  const missing = await request(server(app)).post(LOGOUT).set(COOKIE, session);
  expect(missing.status).toBe(403);
  const noCookie = await request(server(app))
    .post(LOGOUT)
    .set(COOKIE, jar(login, names.access))
    .set(CSRF_HEADER, token);
  expect(noCookie.status).toBe(403);
  const crossSite = await request(server(app))
    .post(LOGOUT)
    .set(COOKIE, session)
    .set(CSRF_HEADER, token)
    .set(SEC_FETCH_SITE, "cross-site");
  expect(crossSite.status).toBe(403);
  const still = await request(server(app)).get(ME).set(COOKIE, session);
  expect(still.status).toBe(200);
}

describe("api", () => {
  let app: INestApplication;
  beforeAll(async () => {
    execFileSync("node", ["scripts/truncate-e2e.mjs"], {
      cwd: fileURLToPath(new URL("../../..", import.meta.url)),
      stdio: "inherit",
      env: process.env,
    });
    execFileSync("pnpm", ["--filter", "@demo/api", "exec", "prisma", "db", "seed"], {
      cwd: fileURLToPath(new URL("../../..", import.meta.url)),
      stdio: "inherit",
      env: {
        ...process.env,
        DATABASE_URL: `${process.env["SEED_DATABASE_URL"] ?? ""}_not_e2e`,
      },
    });
    process.env["DATABASE_URL"] = process.env["SEED_DATABASE_URL"];
    await ensureActor();
    app = await boot();
  });
  afterAll(async () => {
    await app.close();
  });

  it("returns health without a session", async () => {
    const res = await request(server(app)).get("/api/v1/health");
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ isOk: true });
  });

  it("returns 401 without a session, in the shared error shape", async () => {
    const res = await request(server(app)).get(ME);
    expect(res.status).toBe(401);
    expect(Object.keys(res.body as object).sort()).toEqual(["code", "message", "requestId"]);
    expect(res.body).toMatchObject({ code: "UNAUTHORIZED" });
    expect(res.headers["x-request-id"]).toBe(Reflect.get(res.body as object, "requestId"));
  });

  it("answers an unknown route with the shared error shape and no stack", async () => {
    const res = await request(server(app)).get("/api/v1/health").set("X-Request-Id", "e2e-req-0001");
    expect(res.status).toBe(200);
    const missing = await request(server(app)).get("/api/v1/does-not-exist").set("X-Request-Id", "e2e-req-0002");
    expect([401, 404]).toContain(missing.status);
    expect(Object.keys(missing.body as object).sort()).toEqual(["code", "message", "requestId"]);
    expect(missing.body).toMatchObject({ requestId: "e2e-req-0002" });
    expect(JSON.stringify(missing.body)).not.toMatch(/\bat \/|node_modules|stack/);
  });

  it("rotates refresh and csrf, then logout needs the rotated csrf", async () => {
    await assertRefreshRotation(app);
  });

  it("sets Secure, HttpOnly, SameSite=Lax cookies with the __Host- prefix in production", async () => {
    await assertProductionCookies(app);
  });

  it("rejects a mutation without the csrf header, without the csrf cookie, or from another site", async () => {
    await assertCsrfDenials(app);
  });

  it("rejects a cross-site login without setting session cookies (login CSRF)", async () => {
    await assertLoginCsrf(app);
  });

  it("locks an account after 5 failed logins with the same 401 an unknown email gets", async () => {
    await assertAccountLockout(app);
  });
});
