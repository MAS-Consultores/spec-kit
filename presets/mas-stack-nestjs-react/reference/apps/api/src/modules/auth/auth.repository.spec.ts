import { describe, expect, it } from "vitest";
import { AuthRepository } from "./auth.repository.js";

const ACCOUNT_KEY = "login-account:abc";

describe("AuthRepository", () => {
  it("bumps the token version inside one transaction", async () => {
    const updates: unknown[] = [];
    const prisma = {
      $transaction: (ops: Promise<unknown>[]) => Promise.all(ops),
      refreshToken: { updateMany: () => Promise.resolve({ count: 1 }) },
      user: {
        update: (args: unknown) => {
          updates.push(args);
          return Promise.resolve({});
        },
      },
    };
    const repository = new AuthRepository(prisma as never);
    await repository.revokeSessions("user-1");
    expect(updates).toEqual([{ where: { id: "user-1" }, data: { tokenVersion: { increment: 1 } } }]);
  });

  it("counts a failed login under the advisory lock and mirrors it on the user in the same transaction", async () => {
    const steps: string[] = [];
    const tx = {
      $executeRaw: (sql: TemplateStringsArray) => {
        steps.push(sql.join("?").includes("pg_advisory_xact_lock") ? "lock" : "exec");
        return Promise.resolve(0);
      },
      $queryRaw: (sql: TemplateStringsArray) => {
        const text = sql.join("?");
        steps.push(text.includes("INSERT INTO rate_limit_buckets") ? "upsert" : "extend");
        return Promise.resolve([{ hits: 5, remaining_ms: 900_000 }]);
      },
      user: {
        updateMany: (args: unknown) => {
          steps.push(`user:${JSON.stringify(args)}`);
          return Promise.resolve({ count: 1 });
        },
      },
    };
    const prisma = {
      $transaction: (run: (client: typeof tx) => Promise<unknown>) => {
        steps.push("begin");
        return run(tx);
      },
    };
    const repository = new AuthRepository(prisma as never);
    const before = Date.now();
    const result = await repository.recordLoginFailure({
      key: ACCOUNT_KEY,
      userId: "user-1",
      policy: { threshold: 5, windowMs: 900_000, cooldownMs: 900_000 },
    });
    expect(result.failures).toBe(5);
    const until = result.lockedUntil?.getTime() ?? 0;
    expect(until).toBeGreaterThanOrEqual(before + 900_000);
    expect(until).toBeLessThanOrEqual(Date.now() + 900_000);
    expect(steps.slice(0, 4)).toEqual(["begin", "lock", "upsert", "extend"]);
    expect(steps[4]).toBe(
      `user:${JSON.stringify({ where: { id: "user-1" }, data: { failedLoginCount: 5, lockedUntil: result.lockedUntil } })}`,
    );
  });

  it("does not touch users for an unknown email and does not lock below the threshold", async () => {
    const steps: string[] = [];
    const tx = {
      $executeRaw: () => Promise.resolve(0),
      $queryRaw: (sql: TemplateStringsArray) => {
        steps.push(sql.join("?").includes("INSERT") ? "upsert" : "extend");
        return Promise.resolve([{ hits: 2, remaining_ms: 0 }]);
      },
      user: { updateMany: () => Promise.reject(new Error("unexpected user write")) },
    };
    const prisma = { $transaction: (run: (client: typeof tx) => Promise<unknown>) => run(tx) };
    const repository = new AuthRepository(prisma as never);
    const result = await repository.recordLoginFailure({
      key: ACCOUNT_KEY,
      userId: null,
      policy: { threshold: 5, windowMs: 900_000, cooldownMs: 900_000 },
    });
    expect(result).toEqual({ failures: 2, lockedUntil: null });
    expect(steps).toEqual(["upsert"]);
  });

  it("clears the bucket and the user counter together on a successful login", async () => {
    const ops: string[] = [];
    const prisma = {
      $transaction: (pending: Promise<unknown>[]) => Promise.all(pending),
      $executeRaw: (sql: TemplateStringsArray, key: string) => {
        ops.push(`${sql.join("?").trim()}|${key}`);
        return Promise.resolve(1);
      },
      user: {
        updateMany: (args: { data: unknown }) => {
          ops.push(JSON.stringify(args.data));
          return Promise.resolve({ count: 1 });
        },
      },
    };
    await new AuthRepository(prisma as never).clearLoginFailures(ACCOUNT_KEY, "user-1");
    expect(ops).toEqual([
      `DELETE FROM rate_limit_buckets WHERE key = ?|${ACCOUNT_KEY}`,
      JSON.stringify({ failedLoginCount: 0, lockedUntil: null }),
    ]);
  });
});
