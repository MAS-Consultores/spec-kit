import { describe, expect, it } from "vitest";
import {
  accessTokenStillValid,
  businessScopes,
  refreshIssuedAfterPasswordChange,
  type AccessPayload,
  type SessionStamp,
} from "./session.token.js";

const changedAt = new Date("2026-01-01T00:00:00.000Z");
const changedAtSeconds = changedAt.getTime() / 1000;

function stamp(overrides: Partial<SessionStamp> = {}): SessionStamp {
  return { tokenVersion: 2, passwordChangedAt: null, shouldChangePassword: false, ...overrides };
}

function payload(overrides: Partial<AccessPayload> = {}): AccessPayload {
  return { sub: "user-1", scopes: [], csrf: "csrf", ver: 2, ...overrides };
}

// specs/001-authenticated-session FR-006: un token emitido antes del cambio de clave o con otra versión no vale.
describe("accessTokenStillValid", () => {
  it("accepts a token with the current version and no password change", () => {
    expect(accessTokenStillValid(stamp(), payload())).toBe(true);
  });

  it("rejects an older or newer token version", () => {
    expect(accessTokenStillValid(stamp(), payload({ ver: 1 }))).toBe(false);
    expect(accessTokenStillValid(stamp(), payload({ ver: 3 }))).toBe(false);
  });

  // specs/002-change-password FR-009: a login right after the change (same second) is valid.
  it("rejects a token from the second before the change and accepts one from the second of the change", () => {
    const user = stamp({ passwordChangedAt: new Date(changedAt.getTime() + 400) });
    expect(accessTokenStillValid(user, payload({ iat: changedAtSeconds - 1 }))).toBe(false);
    expect(accessTokenStillValid(user, payload({ iat: changedAtSeconds }))).toBe(true);
    expect(accessTokenStillValid(user, payload({ iat: changedAtSeconds + 1 }))).toBe(true);
  });

  it("rejects a token without iat once the password changed", () => {
    expect(accessTokenStillValid(stamp({ passwordChangedAt: changedAt }), payload())).toBe(false);
  });
});

describe("refreshIssuedAfterPasswordChange", () => {
  it("accepts any refresh token when the password never changed", () => {
    expect(refreshIssuedAfterPasswordChange(stamp(), undefined)).toBe(true);
  });

  it("refuses refresh tokens from before the second of the change", () => {
    const user = stamp({ passwordChangedAt: changedAt });
    expect(refreshIssuedAfterPasswordChange(user, changedAtSeconds - 1)).toBe(false);
    expect(refreshIssuedAfterPasswordChange(user, changedAtSeconds)).toBe(true);
    expect(refreshIssuedAfterPasswordChange(user, changedAtSeconds + 1)).toBe(true);
    expect(refreshIssuedAfterPasswordChange(user, undefined)).toBe(false);
  });
});

// FR-003: una sesión que debe cambiar la clave no recibe scopes de negocio.
describe("businessScopes", () => {
  const permissions = [{ permission: { code: "users.read" } }, { permission: { code: "users.write" } }];

  it("returns the permission codes of a normal session", () => {
    expect(businessScopes({ ...stamp(), permissions })).toEqual(["users.read", "users.write"]);
  });

  it("returns no scopes when the password must change", () => {
    expect(businessScopes({ ...stamp({ shouldChangePassword: true }), permissions })).toEqual([]);
  });

  it("returns no scopes for a user without permissions", () => {
    expect(businessScopes({ ...stamp(), permissions: [] })).toEqual([]);
  });
});
