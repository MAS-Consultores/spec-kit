import type { ExecutionContext } from "@nestjs/common";
import { describe, expect, it } from "vitest";
import { sensitiveKind } from "../throttle/index.js";
import { AuthController } from "./auth.controller.js";

function contextFor(handler: () => unknown): ExecutionContext {
  return { getHandler: () => handler, getClass: () => AuthController } as unknown as ExecutionContext;
}

describe("AuthController throttling", () => {
  it("puts POST /auth/login, and only the login, under the credentials throttler", () => {
    const proto = AuthController.prototype as unknown as Record<string, () => unknown>;
    const kinds = Object.fromEntries(
      ["login", "refresh", "logout", "me"].map((name) => [name, sensitiveKind(contextFor(proto[name] as () => unknown))]),
    );
    expect(kinds).toEqual({ login: "credentials", refresh: "default", logout: "default", me: "default" });
  });
});
