import { ForbiddenException, SetMetadata, UnauthorizedException } from "@nestjs/common";
import { Reflector } from "@nestjs/core";
import { describe, expect, it } from "vitest";
import { AUTHENTICATED, CAN_KEY, IS_PUBLIC } from "./auth.decorators.js";
import { guardContext as context, type GuardRequest } from "../../../test/guard-context.js";
import { PermissionsGuard } from "./permissions.guard.js";

function handlerWith(key: string | undefined, value?: unknown): () => void {
  const fn = (): void => {};
  if (key !== undefined) SetMetadata(key, value)(fn);
  return fn;
}

const READ_RECORDS = "records:read";

const handlers = {
  health: handlerWith(IS_PUBLIC, true),
  me: handlerWith(AUTHENTICATED, true),
  records: handlerWith(CAN_KEY, READ_RECORDS),
  emptyPermission: handlerWith(CAN_KEY, ""),
  malformed: handlerWith(CAN_KEY, "records"),
};

function request(user?: { scopes: string[] }, url = "/api/v1/records"): GuardRequest {
  return {
    method: "GET",
    originalUrl: url,
    cookies: {},
    headers: {},
    ...(user === undefined ? {} : { user: { sub: "user-1", csrf: "c", scopes: user.scopes } }),
  };
}

// specs/001-authenticated-session FR-002 y FR-003: permitido y denegado por sesión y por scope; la ability de CASL decide @Can().
describe("PermissionsGuard", () => {
  const guard = new PermissionsGuard(new Reflector());

  it("lets a public handler through without a session", () => {
    expect(guard.canActivate(context("http", request(), handlers.health))).toBe(true);
  });

  it("rejects an authenticated-only handler without a session (401)", () => {
    expect(() => guard.canActivate(context("http", request(), handlers.me))).toThrow(UnauthorizedException);
  });

  it("allows an authenticated-only handler with a session", () => {
    expect(guard.canActivate(context("http", request({ scopes: [] }), handlers.me))).toBe(true);
  });

  it("allows a scoped handler when the session has the scope", () => {
    expect(guard.canActivate(context("http", request({ scopes: [READ_RECORDS] }), handlers.records))).toBe(true);
  });

  it("rejects a scoped handler when the scope is missing (403)", () => {
    expect(() => guard.canActivate(context("http", request({ scopes: ["records:write"] }), handlers.records))).toThrow(
      ForbiddenException,
    );
  });

  it("rejects a scoped handler when the session holds the same action on another resource (403)", () => {
    expect(() => guard.canActivate(context("http", request({ scopes: ["audits:read"] }), handlers.records))).toThrow(
      ForbiddenException,
    );
  });

  it("fails loudly when a handler declares a permission that is not resource:action", () => {
    expect(() => guard.canActivate(context("http", request({ scopes: [READ_RECORDS] }), handlers.malformed))).toThrow(
      /Invalid permission code/,
    );
  });

  it("rejects a scoped handler without a session (403, no scopes)", () => {
    expect(() => guard.canActivate(context("http", request(), handlers.records))).toThrow(ForbiddenException);
  });

  it("treats an empty permission as no permission required", () => {
    expect(guard.canActivate(context("http", request({ scopes: [] }), handlers.emptyPermission))).toBe(true);
  });

  it("ignores non-http contexts and handlers of a controller marked public, but never by URL", () => {
    const publicController = function publicController(): void {};
    SetMetadata(IS_PUBLIC, true)(publicController);
    expect(guard.canActivate(context("rpc", request(), handlers.records))).toBe(true);
    expect(guard.canActivate(context("http", request(), { handler: handlers.records, controller: publicController }))).toBe(true);
    expect(() => guard.canActivate(context("http", request(undefined, "/api/v1/mcp"), handlers.records))).toThrow(
      ForbiddenException,
    );
  });
});
