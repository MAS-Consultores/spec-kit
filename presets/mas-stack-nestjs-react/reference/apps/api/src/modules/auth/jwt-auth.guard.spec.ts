import { ForbiddenException, SetMetadata, UnauthorizedException } from "@nestjs/common";
import { ConfigService } from "@nestjs/config";
import { Reflector } from "@nestjs/core";
import { JwtService } from "@nestjs/jwt";
import { describe, expect, it } from "vitest";
import { guardContext, type GuardRequest } from "../../../test/guard-context.js";
import { ALLOW_RESTRICTED_SESSION, IS_PUBLIC } from "./auth.decorators.js";
import { JwtAuthGuard } from "./jwt-auth.guard.js";
import { JwtStrategy } from "./jwt.strategy.js";
import { SessionCookies } from "./session-cookies.service.js";
import type { SessionLookup } from "./session.service.js";
import type { SessionStamp } from "./session.token.js";

const secret = "test-secret-test-secret";
const plain = (): void => {};
const restrictedAllowed = (): void => {};
SetMetadata(ALLOW_RESTRICTED_SESSION, true)(restrictedAllowed);
const publicHandler = (): void => {};
SetMetadata(IS_PUBLIC, true)(publicHandler);

function request(token?: string, url = "/api/v1/auth/me"): GuardRequest {
  return {
    method: "GET",
    originalUrl: url,
    headers: {},
    cookies: token !== undefined && token.length > 0 ? { "__Host-access_token": token } : {},
  };
}

function sessions(stamp: SessionStamp | null): SessionLookup {
  return { findStamp: () => Promise.resolve(stamp) } as unknown as SessionLookup;
}

// specs/001-authenticated-session FR-002, FR-006 and FR-009.
describe("JwtAuthGuard", () => {
  const jwt = new JwtService({ secret });
  const config = new ConfigService({ JWT_ACCESS_SECRET: secret, isCookieSecure: true, CSRF_SECRET: "csrf-secret" });
  const strategy = new JwtStrategy(config, new SessionCookies(config));
  const open: SessionStamp = { tokenVersion: 0, passwordChangedAt: null, shouldChangePassword: false };
  const restricted: SessionStamp = { ...open, shouldChangePassword: true };

  function guard(stamp: SessionStamp | null = open): JwtAuthGuard {
    return new JwtAuthGuard(new Reflector(), sessions(stamp));
  }

  function token(ver = 0): string {
    return jwt.sign({ sub: "user-1", scopes: ["records:read"], csrf: "csrf", ver });
  }

  it("keeps only the session claims from the passport-jwt payload", () => {
    expect(strategy.validate({ sub: "user-1", scopes: [], csrf: "n", ver: 2, iat: 10, exp: 20 })).toEqual({
      sub: "user-1",
      scopes: [],
      csrf: "n",
      ver: 2,
      iat: 10,
    });
  });

  it("does not intercept a non-http context", async () => {
    await expect(guard().canActivate(guardContext("rpc", request(), plain))).resolves.toBe(true);
  });

  it("rejects an http request without a cookie", async () => {
    await expect(guard().canActivate(guardContext("http", request(), plain))).rejects.toBeInstanceOf(
      UnauthorizedException,
    );
  });

  it("rejects a forged or expired access token", async () => {
    const forged = new JwtService({ secret: "another-secret-another" }).sign({ sub: "user-1", ver: 0 });
    const expired = jwt.sign({ sub: "user-1", scopes: [], csrf: "c", ver: 0 }, { expiresIn: -1 });
    for (const bad of [forged, expired]) {
      await expect(guard().canActivate(guardContext("http", request(bad), plain))).rejects.toBeInstanceOf(
        UnauthorizedException,
      );
    }
  });

  it("accepts a valid access token", async () => {
    await expect(guard().canActivate(guardContext("http", request(token()), plain))).resolves.toBe(true);
  });

  it("lets a public handler or a controller marked public through without a session", async () => {
    const mcpController = function mcpController(): void {};
    SetMetadata(IS_PUBLIC, true)(mcpController);
    await expect(guard().canActivate(guardContext("http", request(), publicHandler))).resolves.toBe(true);
    await expect(guard().canActivate(guardContext("http", request(undefined, "/api/v1/mcp"), { handler: plain, controller: mcpController }))).resolves.toBe(
      true,
    );
  });

  it("never exempts by URL: the mcp path on an undecorated handler needs a session", async () => {
    for (const url of ["/api/v1/mcp", "/api/v1/mcp?next=/records", "/api/v1/records?next=/mcp"]) {
      await expect(guard().canActivate(guardContext("http", request(undefined, url), plain))).rejects.toBeInstanceOf(
        UnauthorizedException,
      );
    }
  });

  it("rejects an access token from before the password change or an older version", async () => {
    const changed = new Date(Date.now() + 60_000);
    await expect(
      guard({ ...open, passwordChangedAt: changed }).canActivate(guardContext("http", request(token()), plain)),
    ).rejects.toBeInstanceOf(UnauthorizedException);
    await expect(
      guard({ ...open, tokenVersion: 1 }).canActivate(guardContext("http", request(token(0)), plain)),
    ).rejects.toBeInstanceOf(UnauthorizedException);
  });

  it("rejects a deleted user", async () => {
    await expect(guard(null).canActivate(guardContext("http", request(token()), plain))).rejects.toBeInstanceOf(
      UnauthorizedException,
    );
  });

  it("answers 403 to a restricted session on a handler without @AllowRestrictedSession(), whatever the URL", async () => {
    await expect(
      guard(restricted).canActivate(guardContext("http", request(token(), "/api/v1/auth/me"), plain)),
    ).rejects.toBeInstanceOf(ForbiddenException);
  });

  it("lets a restricted session reach a handler marked @AllowRestrictedSession()", async () => {
    await expect(
      guard(restricted).canActivate(guardContext("http", request(token(), "/api/v1/anything"), restrictedAllowed)),
    ).resolves.toBe(true);
  });
});
