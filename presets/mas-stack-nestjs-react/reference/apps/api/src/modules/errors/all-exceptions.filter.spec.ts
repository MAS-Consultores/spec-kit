import { BadRequestException, ForbiddenException, HttpException, HttpStatus, Logger, type ArgumentsHost } from "@nestjs/common";
import { ThrottlerException } from "@nestjs/throttler";
import {
  PrismaClientInitializationError,
  PrismaClientKnownRequestError,
  PrismaClientUnknownRequestError,
} from "@prisma/client/runtime/client";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AllExceptionsFilter, REQUEST_ID_HEADER, errorOutcome } from "./all-exceptions.filter.js";

interface Sent {
  status: number;
  body: unknown;
  headers: Record<string, string>;
}

const PRISMA_VERSION = "7.10.1";
const GENERIC = { code: "INTERNAL_ERROR", message: "Internal server error." };
const YOU_CANNOT_EDIT = "errors.records.forbidden";
const LEAKY_SQL = 'Invalid `prisma.user.create()` invocation: relation "User" column password_hash SELECT * FROM "User"';

function host(type: string, headers: Record<string, string> = {}, isStarted = false): { host: ArgumentsHost; sent: Sent } {
  const sent: Sent = { status: 0, body: undefined, headers: {} };
  const response = {
    headersSent: isStarted,
    setHeader: (name: string, value: string) => {
      sent.headers[name] = value;
    },
    status: (code: number) => {
      sent.status = code;
      return {
        json: (body: unknown) => {
          sent.body = body;
        },
      };
    },
  };
  const request = { method: "POST", originalUrl: "/api/v1/things", headers };
  const stub = {
    getType: () => type,
    switchToHttp: () => ({ getRequest: () => request, getResponse: () => response, getNext: () => undefined }),
  };
  return { host: stub as unknown as ArgumentsHost, sent };
}

function run(exception: unknown, headers: Record<string, string> = {}): Sent {
  const { host: argumentsHost, sent } = host("http", headers);
  new AllExceptionsFilter().catch(exception, argumentsHost);
  return sent;
}

function keysOf(body: unknown): string[] {
  return typeof body === "object" && body !== null ? Object.keys(body).sort() : [];
}

describe("AllExceptionsFilter", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("answers every error with exactly code, message and requestId", () => {
    vi.spyOn(Logger.prototype, "warn").mockImplementation(() => undefined);
    vi.spyOn(Logger.prototype, "error").mockImplementation(() => undefined);
    const cases: unknown[] = [new ForbiddenException(), new Error("boom"), "a string", undefined, new ThrottlerException()];
    for (const exception of cases) {
      expect(keysOf(run(exception).body)).toEqual(["code", "message", "requestId"]);
    }
  });

  it("keeps the status, code and message of a client HttpException", () => {
    vi.spyOn(Logger.prototype, "warn").mockImplementation(() => undefined);
    const sent = run(new ForbiddenException(YOU_CANNOT_EDIT));
    expect(sent.status).toBe(HttpStatus.FORBIDDEN);
    expect(sent.body).toMatchObject({ code: "FORBIDDEN", message: YOU_CANNOT_EDIT });
    const throttled = run(new ThrottlerException());
    expect(throttled.status).toBe(HttpStatus.TOO_MANY_REQUESTS);
    expect(throttled.body).toMatchObject({ code: "TOO_MANY_REQUESTS" });
  });

  it("joins validation messages and honours an explicit error code", () => {
    vi.spyOn(Logger.prototype, "warn").mockImplementation(() => undefined);
    const sent = run(new BadRequestException({ message: ["email is required", "name is too long"], code: "INVALID_INPUT" }));
    expect(sent.body).toMatchObject({ code: "INVALID_INPUT", message: "email is required; name is too long" });
  });

  it("never sends a stack trace or the message of an unexpected error", () => {
    const logged = vi.spyOn(Logger.prototype, "error").mockImplementation(() => undefined);
    const failure = new TypeError("Cannot read properties of undefined (reading 'secretKey')");
    const sent = run(failure);
    expect(sent.status).toBe(HttpStatus.INTERNAL_SERVER_ERROR);
    expect(sent.body).toMatchObject(GENERIC);
    const text = JSON.stringify(sent.body);
    expect(text).not.toContain("secretKey");
    expect(text).not.toContain("at ");
    expect(String(logged.mock.calls[0]?.[1])).toContain("secretKey");
  });

  it("does not leak Prisma errors: known, unknown and initialization", () => {
    const logged = vi.spyOn(Logger.prototype, "error").mockImplementation(() => undefined);
    const prismaErrors = [
      new PrismaClientKnownRequestError(LEAKY_SQL, { code: "P2010", clientVersion: PRISMA_VERSION }),
      new PrismaClientUnknownRequestError(LEAKY_SQL, { clientVersion: PRISMA_VERSION }),
      new PrismaClientInitializationError("Can't reach database server at db.internal:5432 user=app", PRISMA_VERSION),
    ];
    for (const exception of prismaErrors) {
      const sent = run(exception);
      const text = JSON.stringify(sent.body);
      expect(sent.status).toBe(HttpStatus.INTERNAL_SERVER_ERROR);
      expect(sent.body).toMatchObject(GENERIC);
      for (const secret of ["prisma", "password_hash", "SELECT", "db.internal", "5432", "P2010"]) {
        expect(text).not.toContain(secret);
      }
    }
    expect(logged).toHaveBeenCalledTimes(prismaErrors.length);
    expect(String(logged.mock.calls[0]?.[1])).toContain("password_hash");
  });

  it("maps a unique-constraint or missing-record Prisma error to a generic client error", () => {
    vi.spyOn(Logger.prototype, "warn").mockImplementation(() => undefined);
    const unique = run(new PrismaClientKnownRequestError(LEAKY_SQL, { code: "P2002", clientVersion: PRISMA_VERSION }));
    expect(unique.status).toBe(HttpStatus.CONFLICT);
    expect(unique.body).toMatchObject({ code: "CONFLICT", message: "The resource already exists." });
    expect(JSON.stringify(unique.body)).not.toContain("password_hash");
    const missing = run(new PrismaClientKnownRequestError(LEAKY_SQL, { code: "P2025", clientVersion: PRISMA_VERSION }));
    expect(missing.status).toBe(HttpStatus.NOT_FOUND);
  });

  it("hides the message of a server-side HttpException", () => {
    vi.spyOn(Logger.prototype, "error").mockImplementation(() => undefined);
    const sent = run(new HttpException({ message: "upstream billing at 10.0.0.7 timed out" }, HttpStatus.BAD_GATEWAY));
    expect(sent.status).toBe(HttpStatus.BAD_GATEWAY);
    expect(sent.body).toMatchObject(GENERIC);
  });

  it("logs the requestId the client receives in the body and the header", () => {
    const logged = vi.spyOn(Logger.prototype, "error").mockImplementation(() => undefined);
    const sent = run(new Error("db down"));
    const requestId = (sent.body as { requestId: string }).requestId;
    expect(requestId).toMatch(/^[0-9a-f-]{36}$/);
    expect(sent.headers[REQUEST_ID_HEADER]).toBe(requestId);
    expect(String(logged.mock.calls[0]?.[0])).toContain(`requestId=${requestId}`);
  });

  it("reuses a well-formed inbound X-Request-Id and replaces a malformed one", () => {
    vi.spyOn(Logger.prototype, "warn").mockImplementation(() => undefined);
    const kept = run(new ForbiddenException(), { "x-request-id": "edge-1234abcd" });
    expect(kept.body).toMatchObject({ requestId: "edge-1234abcd" });
    const replaced = run(new ForbiddenException(), { "x-request-id": "bad id\nInjected: yes" });
    expect((replaced.body as { requestId: string }).requestId).not.toContain("Injected");
  });

  it("only logs when the response already started", () => {
    const logged = vi.spyOn(Logger.prototype, "error").mockImplementation(() => undefined);
    const { host: argumentsHost, sent } = host("http", {}, true);
    new AllExceptionsFilter().catch(new Error("late"), argumentsHost);
    expect(sent.status).toBe(0);
    expect(logged).toHaveBeenCalledTimes(1);
  });

  it("rethrows outside HTTP contexts", () => {
    const { host: argumentsHost } = host("rpc");
    const failure = new Error("rpc failure");
    expect(() => {
      new AllExceptionsFilter().catch(failure, argumentsHost);
    }).toThrow(failure);
  });

  it("builds the outcome without a request for other callers", () => {
    expect(errorOutcome(new Error("x"), "req-12345678")).toEqual({
      status: HttpStatus.INTERNAL_SERVER_ERROR,
      body: { ...GENERIC, requestId: "req-12345678" },
    });
  });
});
