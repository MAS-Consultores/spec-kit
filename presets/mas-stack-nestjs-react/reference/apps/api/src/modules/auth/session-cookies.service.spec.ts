import { ConfigService } from "@nestjs/config";
import type { CookieOptions, Request, Response } from "express";
import { describe, expect, it } from "vitest";
import { CSRF_HEADER, REFRESH_COOKIE_PATH, SessionCookies } from "./session-cookies.service.js";

type Written = { name: string; value: string; options: CookieOptions };

function cookiesFor(isSecure: boolean): SessionCookies {
  return new SessionCookies(new ConfigService({ isCookieSecure: isSecure, CSRF_SECRET: "csrf-secret-csrf-secret" }));
}

function response(written: Written[]): Response {
  const res = {
    cookie(name: string, value: string, options: CookieOptions) {
      written.push({ name, value, options });
      return res;
    },
    clearCookie(name: string, options: CookieOptions) {
      written.push({ name, value: "", options });
      return res;
    },
  };
  return res as unknown as Response;
}

function request(parts: { cookies?: Record<string, string>; header?: string; csrf?: string }): Request {
  return {
    method: "POST",
    cookies: parts.cookies ?? {},
    headers: parts.header === undefined ? {} : { [CSRF_HEADER]: parts.header },
    header: (name: string) => (name === CSRF_HEADER ? parts.header : undefined),
    user: parts.csrf === undefined ? undefined : { sub: "user-1", scopes: [], csrf: parts.csrf, ver: 0 },
  } as unknown as Request;
}

function issued(cookies: SessionCookies, nonce = "nonce-1"): { token: string; written: Written[] } {
  const written: Written[] = [];
  const token = cookies.issue(request({}), response(written), { access: "a", refresh: "r", csrfSession: nonce });
  return { token, written };
}

describe("SessionCookies", () => {
  it("writes Secure, HttpOnly, SameSite=Lax cookies with the __Host- prefix in production", () => {
    const { written } = issued(cookiesFor(true));
    expect(written.map((cookie) => cookie.name)).toEqual([
      "__Host-access_token",
      "__Secure-refresh_token",
      "__Host-csrf_token",
    ]);
    for (const cookie of written) {
      expect(cookie.options).toMatchObject({ httpOnly: true, sameSite: "lax", secure: true });
      expect(cookie.options.domain).toBeUndefined();
    }
    expect(written[0]?.options.path).toBe("/");
    expect(written[1]?.options.path).toBe(REFRESH_COOKIE_PATH);
    expect(written[2]?.options.path).toBe("/");
  });

  it("drops Secure and the prefixes only for local HTTP", () => {
    const { written } = issued(cookiesFor(false));
    expect(written.map((cookie) => cookie.name)).toEqual(["access_token", "refresh_token", "csrf_token"]);
    expect(written.every((cookie) => cookie.options.secure === false)).toBe(true);
  });

  it("accepts the issued token sent back in the header with its cookie", () => {
    const cookies = cookiesFor(true);
    const { token, written } = issued(cookies);
    const csrfCookie = written[2]?.value ?? "";
    expect(
      cookies.csrfValid(request({ cookies: { "__Host-csrf_token": csrfCookie }, header: token, csrf: "nonce-1" })),
    ).toBe(true);
  });

  it("rejects a missing header, a missing cookie, another session or a tampered token", () => {
    const cookies = cookiesFor(true);
    const { token, written } = issued(cookies);
    const jar = { "__Host-csrf_token": written[2]?.value ?? "" };
    expect(cookies.csrfValid(request({ cookies: jar, csrf: "nonce-1" }))).toBe(false);
    expect(cookies.csrfValid(request({ header: token, csrf: "nonce-1" }))).toBe(false);
    expect(cookies.csrfValid(request({ cookies: jar, header: token, csrf: "nonce-2" }))).toBe(false);
    // Always differs from the issued token (a fixed "00" suffix matched it 1 time in 256).
    const tampered = `${token.slice(0, -1)}${token.endsWith("0") ? "1" : "0"}`;
    expect(cookies.csrfValid(request({ cookies: { "__Host-csrf_token": tampered }, header: tampered, csrf: "nonce-1" }))).toBe(
      false,
    );
  });

  it("clears the three cookies with the options they were written with", () => {
    const written: Written[] = [];
    cookiesFor(true).clear(response(written));
    expect(written.map((cookie) => [cookie.name, cookie.options.path, cookie.options.secure])).toEqual([
      ["__Host-access_token", "/", true],
      ["__Secure-refresh_token", REFRESH_COOKIE_PATH, true],
      ["__Host-csrf_token", "/", true],
    ]);
  });
});
