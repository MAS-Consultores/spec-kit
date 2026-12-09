import { ConfigService } from "@nestjs/config";
import type { CookieOptions, Request, Response } from "express";
import { describe, expect, it } from "vitest";
import { CSRF_HEADER, LEGACY_REFRESH_COOKIE_PATH, SessionCookies } from "./session-cookies.service.js";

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
  it("writes Secure, HttpOnly, SameSite=Lax cookies with the __Host- prefix in production, refresh included", () => {
    const { written } = issued(cookiesFor(true));
    const set = written.filter((cookie) => cookie.value !== "");
    expect(set.map((cookie) => cookie.name)).toEqual(["__Host-access_token", "__Host-refresh_token", "__Host-csrf_token"]);
    for (const cookie of set) {
      expect(cookie.options).toMatchObject({ httpOnly: true, sameSite: "lax", secure: true, path: "/" });
      expect(cookie.options.domain).toBeUndefined();
    }
  });

  it("clears the pre-mas.7 refresh cookie at its old path when it issues a session", () => {
    const { written } = issued(cookiesFor(true));
    expect(written.at(-1)).toMatchObject({ name: "__Secure-refresh_token", value: "", options: { path: LEGACY_REFRESH_COOKIE_PATH } });
    const local = issued(cookiesFor(false)).written;
    expect(local.at(-1)).toMatchObject({ name: "refresh_token", value: "", options: { path: LEGACY_REFRESH_COOKIE_PATH } });
  });

  it("drops Secure and the prefixes only for local HTTP", () => {
    const { written } = issued(cookiesFor(false));
    const set = written.filter((cookie) => cookie.value !== "");
    expect(set.map((cookie) => cookie.name)).toEqual(["access_token", "refresh_token", "csrf_token"]);
    expect(set.every((cookie) => cookie.options.secure === false && cookie.options.path === "/")).toBe(true);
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

  it("clears the three cookies with the options they were written with, plus the legacy refresh cookie", () => {
    const written: Written[] = [];
    cookiesFor(true).clear(response(written));
    expect(written.map((cookie) => [cookie.name, cookie.options.path, cookie.options.secure])).toEqual([
      ["__Host-access_token", "/", true],
      ["__Host-refresh_token", "/", true],
      ["__Host-csrf_token", "/", true],
      ["__Secure-refresh_token", LEGACY_REFRESH_COOKIE_PATH, true],
    ]);
  });
});
