import { createHash } from "node:crypto";
import { Injectable, UnauthorizedException } from "@nestjs/common";
import { ConfigService } from "@nestjs/config";
import { JwtService } from "@nestjs/jwt";
import { loginSchema } from "@demo/contracts/auth";
import argon2 from "argon2";
import type { Request, Response } from "express";
import { configNumber, configString } from "../../config/read.js";
import { AuthRepository, type AuthUserRecord, type LoginLockoutPolicy } from "./auth.repository.js";
import { SessionCookies } from "./session-cookies.service.js";
import { businessScopes, refreshIssuedAfterPasswordChange } from "./session.token.js";
import { emitAudit } from "../../logging/audit-log.js";
import { SystemClock, SystemIdGenerator } from "../platform/index.js";

const REFRESH_TTL_MS = 604_800_000;
const CSRF_BYTES = 16;

/** Argon2id (m=65536, t=3, p=4), the same parameters as real password hashes. */
export const DUMMY_PASSWORD_HASH =
  "$argon2id$v=19$m=65536,t=3,p=4$i+7v1Y65Et9pQzNYgwqHlw$5tzWjRR6z6jn37Vtr+n0w5HuSE4sjifWd8r4yqclQ4Y";

function storedPasswordHash(user: AuthUserRecord | null): string | null {
  const hash = user?.passwordHash;
  if (typeof hash !== "string" || !hash.startsWith("$argon2")) {
    return null;
  }
  return hash;
}

/** Every login 401 is decided only after a real hash or the dummy hash was verified. */
function loginRejected(user: AuthUserRecord | null, isPasswordValid: boolean): boolean {
  if (user === null || !isPasswordValid || storedPasswordHash(user) === null) {
    return true;
  }
  if (user.isActive === false || user.isLocked === true || user.isBlocked === true) {
    return true;
  }
  if (user.isEmailVerified === false) {
    return true;
  }
  return false;
}

function hashToken(token: string): string {
  return createHash("sha256").update(token).digest("hex");
}

/**
 * Per-account failure bucket. Keyed by the normalized email, not by the user id, so an
 * unknown email is counted and locked exactly like a real one (same 401, same work).
 */
export function loginAccountKey(email: string): string {
  return `login-account:${hashToken(email.trim().toLowerCase())}`;
}

const SECOND_MS = 1000;

@Injectable()
export class AuthService {
  constructor(
    private readonly users: AuthRepository,
    private readonly jwt: JwtService,
    private readonly config: ConfigService,
    private readonly clock: SystemClock,
    private readonly ids: SystemIdGenerator,
    private readonly cookies: SessionCookies,
  ) {}

  async login(body: unknown, http: { req: Request; res: Response }, requestId = "unavailable"): Promise<{ csrfToken: string }> {
    const input = loginSchema.parse(body);
    const policy = this.lockoutPolicy();
    const key = loginAccountKey(input.email);
    const [user, lockedUntil] = await Promise.all([
      this.users.findUserByEmail(input.email),
      this.users.loginLockedUntil(key, policy.threshold),
    ]);
    // Argon2 runs on every path, locked accounts included, so timing does not tell them apart.
    const isValid = await this.verifyPresentedPassword(storedPasswordHash(user), input.password);
    if (lockedUntil !== null) {
      // A locked account answers like a wrong password and does not extend its own cooldown.
      emitAudit({ actor: "anonymous", action: "login_failed", resource: "session", result: "denied", requestId, reason: "locked" });
      throw new UnauthorizedException();
    }
    if (user === null || loginRejected(user, isValid)) {
      await this.users.recordLoginFailure({ key, userId: user?.id ?? null, policy });
      emitAudit({ actor: "anonymous", action: "login_failed", resource: "session", result: "denied", requestId });
      throw new UnauthorizedException();
    }
    await this.users.clearLoginFailures(key, user.id);
    emitAudit({ actor: user.id, action: "login", resource: "session", result: "ok", requestId });
    return { csrfToken: await this.issue(http, user, this.ids.uuid()) };
  }

  async refresh(req: Request, res: Response): Promise<{ csrfToken: string }> {
    const refreshToken = this.cookies.refreshToken(req);
    if (refreshToken === undefined || refreshToken.length === 0) {
      throw new UnauthorizedException();
    }
    const payload = this.readRefresh(refreshToken);
    const row = await this.users.findRefreshByHash(hashToken(refreshToken));
    if (row === null || row.revokedAt !== null || row.expiresAt.getTime() < this.clock.now()) {
      if (row !== null && row.revokedAt !== null) {
        await this.users.revokeFamily(row.familyId);
      }
      throw new UnauthorizedException();
    }
    await this.users.revokeById(row.id);
    const user = await this.users.findUserById(payload.sub);
    if (user === null || !refreshIssuedAfterPasswordChange(user, payload.iat)) {
      throw new UnauthorizedException();
    }
    return { csrfToken: await this.issue({ req, res }, user, row.familyId) };
  }

  async logout(userId: string, res: Response): Promise<void> {
    await this.users.revokeSessions(userId);
    this.cookies.clear(res);
  }

  private lockoutPolicy(): LoginLockoutPolicy {
    return {
      threshold: configNumber(this.config, "LOGIN_LOCKOUT_THRESHOLD"),
      windowMs: configNumber(this.config, "LOGIN_LOCKOUT_WINDOW_SECONDS") * SECOND_MS,
      cooldownMs: configNumber(this.config, "LOGIN_LOCKOUT_COOLDOWN_SECONDS") * SECOND_MS,
    };
  }

  private async verifyPresentedPassword(hash: string | null, password: string): Promise<boolean> {
    return argon2.verify(hash ?? DUMMY_PASSWORD_HASH, password);
  }

  private readRefresh(refreshToken: string): { sub: string; iat?: number } {
    try {
      return this.jwt.verify(refreshToken, {
        secret: configString(this.config, "JWT_REFRESH_SECRET"),
      });
    } catch {
      throw new UnauthorizedException();
    }
  }

  private async issue(
    http: { req: Request; res: Response },
    user: AuthUserRecord,
    familyId: string,
  ): Promise<string> {
    const csrf = this.ids.bytes(CSRF_BYTES).toString("hex");
    const access = this.jwt.sign(
      { sub: user.id, scopes: businessScopes(user), csrf, ver: user.tokenVersion },
      { expiresIn: "15m" },
    );
    const refresh = this.jwt.sign(
      { sub: user.id, family: familyId, jti: this.ids.uuid() },
      { secret: configString(this.config, "JWT_REFRESH_SECRET"), expiresIn: "7d" },
    );
    await this.users.createRefresh({
      userId: user.id,
      familyId,
      tokenHash: hashToken(refresh),
      expiresAt: new Date(this.clock.now() + REFRESH_TTL_MS),
    });
    return this.cookies.issue(http.req, http.res, { access, refresh, csrfSession: csrf });
  }
}
