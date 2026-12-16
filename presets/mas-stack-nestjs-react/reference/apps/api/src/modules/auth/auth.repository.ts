import { Injectable } from "@nestjs/common";
import { PrismaService } from "../prisma/index.js";
import type { SessionStamp } from "./session.token.js";

export interface AuthUserRecord extends SessionStamp {
  id: string;
  passwordHash: string | null;
  /** Omitted on the skeleton user. `false` rejects the login after Argon2. */
  isActive?: boolean;
  /** `true` rejects the login after Argon2. `isBlocked` is the same gate. */
  isLocked?: boolean;
  isBlocked?: boolean;
  /** `false` means a required email is missing or unverified. */
  isEmailVerified?: boolean;
  permissions: { permission: { code: string } }[];
}

function toRecord(row: {
  id: string;
  passwordHash: string | null;
  tokenVersion: number;
  passwordChangedAt: Date | null;
  lockedUntil: Date | null;
  permissions: { permission: { code: string } }[];
} & Record<"mustChangePassword", boolean>): AuthUserRecord {
  return {
    id: row.id,
    passwordHash: row.passwordHash,
    tokenVersion: row.tokenVersion,
    passwordChangedAt: row.passwordChangedAt,
    shouldChangePassword: row["mustChangePassword"],
    isLocked: row.lockedUntil !== null && row.lockedUntil.getTime() > Date.now(),
    permissions: row.permissions,
  };
}

/** Failed logins per account (control 7). `threshold` failures inside `windowMs` lock it for `cooldownMs`. */
export interface LoginLockoutPolicy {
  threshold: number;
  windowMs: number;
  cooldownMs: number;
}

export interface LoginFailure {
  failures: number;
  lockedUntil: Date | null;
}

/**
 * `remaining_ms` instead of `expires_at`: the buckets compare against the database `NOW()`,
 * and a `TIMESTAMP` read back into JS would shift by the session time zone.
 */
interface FailureRow {
  hits: number;
  remaining_ms: number;
}

function untilFrom(row: FailureRow | undefined): Date | null {
  return row === undefined ? null : new Date(Date.now() + row.remaining_ms);
}

type RawTx = Pick<PrismaService, "$executeRaw" | "$queryRaw" | "user">;

export interface RefreshRow {
  id: string;
  revokedAt: Date | null;
  expiresAt: Date;
  familyId: string;
}

@Injectable()
export class AuthRepository {
  constructor(private readonly prisma: PrismaService) {}

  async findUserByEmail(email: string): Promise<AuthUserRecord | null> {
    const row = await this.prisma.user.findFirst({
      where: { email, deletedAt: null },
      include: { permissions: { include: { permission: true } } },
    });
    return row === null ? null : toRecord(row);
  }

  async findUserById(id: string): Promise<AuthUserRecord | null> {
    const row = await this.prisma.user.findFirst({
      where: { id, deletedAt: null },
      include: { permissions: { include: { permission: true } } },
    });
    return row === null ? null : toRecord(row);
  }

  async findStamp(userId: string): Promise<SessionStamp | null> {
    const row = await this.prisma.user.findFirst({
      where: { id: userId, deletedAt: null },
      select: { tokenVersion: true, passwordChangedAt: true, mustChangePassword: true },
    });
    if (row === null) return null;
    return {
      tokenVersion: row.tokenVersion,
      passwordChangedAt: row.passwordChangedAt,
      shouldChangePassword: row.mustChangePassword,
    };
  }

  findRefreshByHash(tokenHash: string): Promise<RefreshRow | null> {
    return this.prisma.refreshToken.findUnique({ where: { tokenHash } });
  }

  revokeFamily(familyId: string): Promise<unknown> {
    return this.prisma.refreshToken.updateMany({
      where: { familyId, revokedAt: null },
      data: { revokedAt: new Date() },
    });
  }

  revokeById(id: string): Promise<unknown> {
    return this.prisma.refreshToken.update({
      where: { id },
      data: { revokedAt: new Date() },
    });
  }

  createRefresh(input: {
    userId: string;
    familyId: string;
    tokenHash: string;
    expiresAt: Date;
  }): Promise<unknown> {
    return this.prisma.refreshToken.create({ data: input });
  }

  /**
   * When the account bucket (`login-account:<sha256 email>`) is over the threshold, the end of
   * its cooldown. The key exists for unknown emails too, so a lockout never reveals an account.
   */
  async loginLockedUntil(key: string, threshold: number): Promise<Date | null> {
    const rows = await this.prisma.$queryRaw<FailureRow[]>`
      SELECT hits, (EXTRACT(EPOCH FROM (expires_at - NOW())) * 1000)::float8 AS remaining_ms
      FROM rate_limit_buckets
      WHERE key = ${key} AND hits >= ${threshold} AND expires_at > NOW()
    `;
    return untilFrom(rows[0]);
  }

  /**
   * Counts one failed login in the same transaction (and advisory lock) as the rate-limit upsert,
   * so parallel guesses cannot all read the old count. The user row mirrors the counter.
   */
  recordLoginFailure(input: { key: string; userId: string | null; policy: LoginLockoutPolicy }): Promise<LoginFailure> {
    return this.prisma.$transaction((tx) => this.lockedFailure(tx, input));
  }

  /** A successful login resets the account counter and the lock. */
  clearLoginFailures(key: string, userId: string): Promise<unknown> {
    return this.prisma.$transaction([
      this.prisma.$executeRaw`DELETE FROM rate_limit_buckets WHERE key = ${key}`,
      this.prisma.user.updateMany({
        where: { id: userId, OR: [{ failedLoginCount: { gt: 0 } }, { lockedUntil: { not: null } }] },
        data: { failedLoginCount: 0, lockedUntil: null },
      }),
    ]);
  }

  private async lockedFailure(
    tx: RawTx,
    input: { key: string; userId: string | null; policy: LoginLockoutPolicy },
  ): Promise<LoginFailure> {
    const { key, userId, policy } = input;
    await tx.$executeRaw`SELECT pg_advisory_xact_lock(hashtext(${key}))`;
    const rows = await tx.$queryRaw<FailureRow[]>`
      INSERT INTO rate_limit_buckets (key, hits, expires_at)
      VALUES (${key}, 1, NOW() + (${policy.windowMs} * INTERVAL '1 millisecond'))
      ON CONFLICT (key) DO UPDATE SET
        hits = CASE
          WHEN rate_limit_buckets.expires_at <= NOW() THEN 1
          ELSE rate_limit_buckets.hits + 1
        END,
        expires_at = CASE
          WHEN rate_limit_buckets.expires_at <= NOW() THEN NOW() + (${policy.windowMs} * INTERVAL '1 millisecond')
          ELSE rate_limit_buckets.expires_at
        END
      RETURNING hits, 0::float8 AS remaining_ms
    `;
    const failures = rows[0]?.hits ?? 1;
    let lockedUntil: Date | null = null;
    if (failures >= policy.threshold) {
      const locked = await tx.$queryRaw<FailureRow[]>`
        UPDATE rate_limit_buckets
        SET expires_at = NOW() + (${policy.cooldownMs} * INTERVAL '1 millisecond')
        WHERE key = ${key}
        RETURNING hits, (${policy.cooldownMs})::float8 AS remaining_ms
      `;
      lockedUntil = untilFrom(locked[0]);
    }
    if (userId !== null) {
      await tx.user.updateMany({ where: { id: userId }, data: { failedLoginCount: failures, lockedUntil } });
    }
    return { failures, lockedUntil };
  }

  revokeSessions(userId: string): Promise<unknown> {
    return this.prisma.$transaction([
      this.prisma.refreshToken.updateMany({
        where: { userId, revokedAt: null },
        data: { revokedAt: new Date() },
      }),
      this.prisma.user.update({
        where: { id: userId },
        data: { tokenVersion: { increment: 1 } },
      }),
    ]);
  }
}
