import { describe, expect, it } from "vitest";
import { readAppEnv } from "./env.js";

const base = {
  DATABASE_URL: "postgresql://u:p@127.0.0.1:5432/app",
  JWT_ACCESS_SECRET: "access",
  JWT_REFRESH_SECRET: "refresh",
  CSRF_SECRET: "csrf",
};

describe("readAppEnv", () => {
  it("requires CSRF_SECRET", () => {
    expect(() => readAppEnv({ ...base, CSRF_SECRET: "" })).toThrow(/Missing CSRF_SECRET/);
  });

  it("keeps cookies Secure unless COOKIE_SECURE turns them off", () => {
    expect(readAppEnv(base).isCookieSecure).toBe(true);
    expect(readAppEnv({ ...base, COOKIE_SECURE: "false" }).isCookieSecure).toBe(false);
    expect(readAppEnv({ ...base, COOKIE_SECURE: "1" }).isCookieSecure).toBe(true);
  });

  it("rejects a COOKIE_SECURE value that is not a flag", () => {
    expect(() => readAppEnv({ ...base, COOKIE_SECURE: "yes" })).toThrow(/Invalid COOKIE_SECURE/);
  });
});
