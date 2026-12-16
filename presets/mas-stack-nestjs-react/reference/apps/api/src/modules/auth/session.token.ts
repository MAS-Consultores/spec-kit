import type { Request } from "express";

export interface AccessPayload {
  sub: string;
  scopes: string[];
  csrf: string;
  ver: number;
  iat?: number;
  exp?: number;
}

/** HTTP request after the JWT guard: `user` is the verified access-token payload. */
export type SessionRequest = Request & { user?: AccessPayload };

export interface SessionStamp {
  tokenVersion: number;
  passwordChangedAt: Date | null;
  shouldChangePassword: boolean;
}

export function businessScopes(
  user: SessionStamp & { permissions: { permission: { code: string } }[] },
): string[] {
  if (user.shouldChangePassword) {
    return [];
  }
  return user.permissions.map((row) => row.permission.code);
}

const MILLISECONDS_PER_SECOND = 1000;

/**
 * JWT `iat` has whole seconds, so a token from the second of the change counts as issued after it.
 * Tokens issued earlier in that second are still refused: the change increments `tokenVersion`
 * (access tokens) and revokes every refresh token row.
 */
function issuedAfterChange(user: SessionStamp, issuedAtSeconds: number | undefined): boolean {
  if (user.passwordChangedAt === null) {
    return true;
  }
  if (typeof issuedAtSeconds !== "number") {
    return false;
  }
  return issuedAtSeconds >= Math.floor(user.passwordChangedAt.getTime() / MILLISECONDS_PER_SECOND);
}

/** Reject tokens from before a password change or an older token version. */
export function accessTokenStillValid(user: SessionStamp, payload: AccessPayload): boolean {
  return payload.ver === user.tokenVersion && issuedAfterChange(user, payload.iat);
}

/** Refresh tokens carry `iat`, not the access-token version claim; their rows are revoked at the change. */
export function refreshIssuedAfterPasswordChange(user: SessionStamp, issuedAtSeconds: number | undefined): boolean {
  return issuedAfterChange(user, issuedAtSeconds);
}
