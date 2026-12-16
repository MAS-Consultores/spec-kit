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

  it("ships the login lockout and the credential IP limit on by default", () => {
    const env = readAppEnv(base);
    expect(env.LOGIN_IP_THROTTLE_LIMIT).toBe(10);
    expect(env.LOGIN_LOCKOUT_THRESHOLD).toBe(5);
    expect(env.LOGIN_LOCKOUT_WINDOW_SECONDS).toBe(900);
    expect(env.LOGIN_LOCKOUT_COOLDOWN_SECONDS).toBe(900);
    expect(readAppEnv({ ...base, LOGIN_LOCKOUT_THRESHOLD: "3" }).LOGIN_LOCKOUT_THRESHOLD).toBe(3);
  });

  it("rejects a lockout or credential limit of 0, which would turn the control off", () => {
    expect(() => readAppEnv({ ...base, LOGIN_LOCKOUT_THRESHOLD: "0" })).toThrow(/Invalid LOGIN_LOCKOUT_THRESHOLD/);
    expect(() => readAppEnv({ ...base, LOGIN_IP_THROTTLE_LIMIT: "0" })).toThrow(/Invalid LOGIN_IP_THROTTLE_LIMIT/);
  });
});
