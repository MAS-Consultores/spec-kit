import { type ExecutionContext, ForbiddenException, SetMetadata } from "@nestjs/common";
import { ConfigService } from "@nestjs/config";
import { Reflector } from "@nestjs/core";
import { describe, expect, it } from "vitest";
import { IS_PUBLIC, SKIP_CSRF } from "./auth.decorators.js";
import { CsrfGuard } from "./csrf.guard.js";
import type { SessionCookies } from "./session-cookies.service.js";

type Target = () => void;
type Shape = { method?: string; url?: string; headers?: Record<string, string>; handler?: Target; controller?: Target };

/** A function object carrying class or handler metadata, the way Nest decorators store it. */
function marked(key: string): Target {
  const target = function marked(): void {};
  SetMetadata(key, true)(target);
  return target;
}

function context(shape: Shape, type = "http"): ExecutionContext {
  const headers = shape.headers ?? {};
  const request = {
    method: shape.method ?? "POST",
    originalUrl: shape.url ?? "/api/v1/auth/logout",
    header: (name: string) => headers[name],
  };
  const stub = {
    getType: () => type,
    getHandler: () => shape.handler ?? function handler(): void {},
    getClass: () => shape.controller ?? function Controller(): void {},
    switchToHttp: () => ({ getRequest: () => request }),
  };
  return stub as unknown as ExecutionContext;
}

function guard(isTokenValid: boolean, corsOrigin = ""): CsrfGuard {
  const cookies = { csrfValid: () => isTokenValid } as unknown as SessionCookies;
  return new CsrfGuard(new Reflector(), cookies, new ConfigService({ CORS_ORIGIN: corsOrigin }));
}

const CROSS_SITE = { "sec-fetch-site": "cross-site" };
const APP_ORIGIN = "https://app.example.test";

function publicLogin(): { url: string; handler: Target } {
  return { url: "/api/v1/auth/login", handler: marked(IS_PUBLIC) };
}

describe("CsrfGuard", () => {
  it("lets safe methods, public or @SkipCsrf() handlers and controllers, and non-http contexts through", () => {
    expect(guard(false).canActivate(context({ method: "GET" }))).toBe(true);
    expect(guard(false).canActivate(context({ controller: marked(IS_PUBLIC) }))).toBe(true);
    expect(guard(false).canActivate(context({ handler: marked(SKIP_CSRF) }))).toBe(true);
    expect(guard(false).canActivate(context({}, "rpc"))).toBe(true);
  });

  it("never exempts by URL: an undecorated handler under /mcp needs the token", () => {
    expect(() => guard(false).canActivate(context({ url: "/api/v1/mcp" }))).toThrow(ForbiddenException);
  });

  it("rejects a mutation without a valid csrf-csrf token", () => {
    expect(() => guard(false).canActivate(context({}))).toThrow(ForbiddenException);
  });

  it("accepts a mutation with a valid token from the same site", () => {
    expect(guard(true).canActivate(context({ headers: { "sec-fetch-site": "same-origin" } }))).toBe(true);
  });

  it("rejects a cross-site mutation even with a valid token", () => {
    expect(() => guard(true).canActivate(context({ headers: { "sec-fetch-site": "cross-site" } }))).toThrow(
      ForbiddenException,
    );
  });

  it("rejects a cross-site POST to a @Public() handler such as login (login CSRF)", () => {
    const login = publicLogin();
    expect(() => guard(false).canActivate(context({ ...login, headers: CROSS_SITE }))).toThrow(
      ForbiddenException,
    );
    expect(() => guard(true).canActivate(context({ ...login, controller: marked(IS_PUBLIC), headers: CROSS_SITE }))).toThrow(
      ForbiddenException,
    );
  });

  it("lets a same-origin or header-less POST to a @Public() handler through without a csrf token", () => {
    const login = publicLogin();
    expect(guard(false).canActivate(context({ ...login, headers: { "sec-fetch-site": "same-origin" } }))).toBe(true);
    expect(guard(false).canActivate(context({ ...login, headers: { "sec-fetch-site": "none" } }))).toBe(true);
    expect(guard(false).canActivate(context(login))).toBe(true);
  });

  it("rejects a foreign Origin on a @Public() POST when CORS_ORIGIN is set", () => {
    const direct = guard(false, APP_ORIGIN);
    const login = publicLogin();
    expect(() => direct.canActivate(context({ ...login, headers: { origin: "https://evil.example.test" } }))).toThrow(
      ForbiddenException,
    );
    expect(direct.canActivate(context({ ...login, headers: { origin: APP_ORIGIN } }))).toBe(true);
  });

  it("keeps @SkipCsrf() as the Bearer exemption, even without Sec-Fetch-Site checks", () => {
    expect(guard(false).canActivate(context({ handler: marked(SKIP_CSRF), headers: CROSS_SITE }))).toBe(true);
  });

  it("does not check the origin of safe methods on public handlers", () => {
    expect(guard(false).canActivate(context({ method: "GET", handler: marked(IS_PUBLIC), headers: CROSS_SITE }))).toBe(true);
  });

  it("rejects an Origin outside CORS_ORIGIN when the API is called directly", () => {
    const direct = guard(true, APP_ORIGIN);
    expect(() => direct.canActivate(context({ headers: { origin: "https://evil.example.test" } }))).toThrow(
      ForbiddenException,
    );
    expect(direct.canActivate(context({ headers: { origin: APP_ORIGIN } }))).toBe(true);
  });
});
