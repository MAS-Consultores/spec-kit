import { UnauthorizedException } from "@nestjs/common";
import { ConfigService } from "@nestjs/config";
import { JwtService } from "@nestjs/jwt";
import argon2 from "argon2";
import type { Request, Response } from "express";
import { describe, expect, it, vi } from "vitest";
import { AuthService, loginAccountKey } from "./auth.service.js";
import type { AuthRepository, AuthUserRecord, LoginLockoutPolicy } from "./auth.repository.js";
import { SessionCookies } from "./session-cookies.service.js";

const EMAIL = "locked@infra.test";
const SECRET = "the-right-password";
const GUESS = "a-wrong-guess";
const COOLDOWN_MS = 900_000;

const policyEnv = {
  JWT_REFRESH_SECRET: "lockout-refresh-secret-lockout-refresh",
  LOGIN_LOCKOUT_THRESHOLD: 5,
  LOGIN_LOCKOUT_WINDOW_SECONDS: 900,
  LOGIN_LOCKOUT_COOLDOWN_SECONDS: COOLDOWN_MS / 1000,
};
const sessionCookies = new SessionCookies(
  new ConfigService({ isCookieSecure: false, CSRF_SECRET: "lockout-csrf-secret-lockout-csrf" }),
);
const idSource = { uuid: () => "00000000-0000-4000-8000-00000000000a", bytes: (n: number) => Buffer.alloc(n, 7) };

const hashed: Promise<string> = argon2.hash(SECRET, { type: argon2.argon2id });

async function account(): Promise<AuthUserRecord> {
  const passwordHash = await hashed;
  return { id: "user-7", passwordHash, tokenVersion: 0, shouldChangePassword: false, passwordChangedAt: null, permissions: [] };
}

function sink(): Response {
  return { cookie: () => undefined, clearCookie: () => undefined, getHeader: () => undefined } as unknown as Response;
}

/** In-memory account buckets with the same rules as AuthRepository's SQL. */
function bucketStore(record: AuthUserRecord | null, at: { ms: number }) {
  const buckets = new Map<string, { hits: number; expiresAt: number }>();
  const userWrites: { failedLoginCount: number; lockedUntil: Date | null }[] = [];
  const live = (key: string) => {
    const bucket = buckets.get(key);
    return bucket !== undefined && bucket.expiresAt > at.ms ? bucket : undefined;
  };
  const fail = (input: { key: string; userId: string | null; policy: LoginLockoutPolicy }) => {
    const bucket = live(input.key) ?? { hits: 0, expiresAt: at.ms + input.policy.windowMs };
    bucket.hits += 1;
    const lockedUntil = bucket.hits >= input.policy.threshold ? new Date((bucket.expiresAt = at.ms + input.policy.cooldownMs)) : null;
    buckets.set(input.key, bucket);
    if (input.userId !== null) userWrites.push({ failedLoginCount: bucket.hits, lockedUntil });
    return Promise.resolve({ failures: bucket.hits, lockedUntil });
  };
  const repository = {
    findUserByEmail: () => Promise.resolve(record),
    createRefresh: () => Promise.resolve(undefined),
    loginLockedUntil: (key: string, threshold: number) => {
      const bucket = live(key);
      return Promise.resolve(bucket !== undefined && bucket.hits >= threshold ? new Date(bucket.expiresAt) : null);
    },
    recordLoginFailure: fail,
    clearLoginFailures: (key: string) => {
      buckets.delete(key);
      userWrites.push({ failedLoginCount: 0, lockedUntil: null });
      return Promise.resolve(undefined);
    },
  };
  return { repository: repository as unknown as AuthRepository, buckets, userWrites };
}

function harness(record: AuthUserRecord | null, at = { ms: Date.now() }) {
  const store = bucketStore(record, at);
  const service = new AuthService(
    store.repository,
    new JwtService({ secret: "lockout-access-secret-lockout-access" }),
    new ConfigService(policyEnv),
    { now: () => at.ms },
    idSource,
    sessionCookies,
  );
  const attempt = (password: string, email = EMAIL): Promise<unknown> =>
    service
      .login({ email, password }, { req: { cookies: {}, headers: {} } as unknown as Request, res: sink() })
      .then(() => "ok")
      .catch((caught: unknown) => (caught instanceof UnauthorizedException ? caught.getResponse() : caught));
  return { ...store, attempt, at };
}

const REJECTED = new UnauthorizedException().getResponse();

describe("login lockout", () => {
  it("counts each failure per account and resets the counter on a successful login", async () => {
    const { attempt, buckets, userWrites } = harness(await account());
    expect(await attempt(GUESS)).toEqual(REJECTED);
    expect(await attempt(GUESS)).toEqual(REJECTED);
    expect(buckets.get(loginAccountKey(EMAIL))?.hits).toBe(2);
    expect(userWrites.at(-1)).toEqual({ failedLoginCount: 2, lockedUntil: null });
    expect(await attempt(SECRET)).toBe("ok");
    expect(buckets.has(loginAccountKey(EMAIL))).toBe(false);
    expect(userWrites.at(-1)).toEqual({ failedLoginCount: 0, lockedUntil: null });
  });

  it("locks after 5 failures, rejects even the right password with the same 401, then reopens after the cooldown", async () => {
    const { attempt, buckets, userWrites, at } = harness(await account());
    for (let i = 0; i < 5; i += 1) expect(await attempt(GUESS)).toEqual(REJECTED);
    expect(userWrites.at(-1)?.lockedUntil).toBeInstanceOf(Date);
    const verify = vi.spyOn(argon2, "verify");
    expect(await attempt(SECRET)).toEqual(REJECTED);
    // Locked attempts still pay Argon2 and do not extend the cooldown.
    expect(verify).toHaveBeenCalledWith(await hashed, SECRET);
    verify.mockRestore();
    expect(buckets.get(loginAccountKey(EMAIL))?.hits).toBe(5);
    at.ms += COOLDOWN_MS + 1;
    expect(await attempt(SECRET)).toBe("ok");
  });

  it("shares one counter across email case and spacing variants", async () => {
    const { attempt, buckets } = harness(await account());
    expect(loginAccountKey(" Locked@Infra.TEST ")).toBe(loginAccountKey(EMAIL));
    await attempt(GUESS, "LOCKED@infra.test");
    await attempt(GUESS);
    expect(buckets.get(loginAccountKey(EMAIL))?.hits).toBe(2);
  });

  it("locks an unknown email the same way, so the lockout does not reveal which accounts exist", async () => {
    const { attempt, buckets, userWrites } = harness(null);
    for (let i = 0; i < 6; i += 1) expect(await attempt(GUESS)).toEqual(REJECTED);
    expect(buckets.get(loginAccountKey(EMAIL))?.hits).toBe(5);
    expect(userWrites).toEqual([]);
  });
});
