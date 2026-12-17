import type { ExecutionContext } from "@nestjs/common";
import { describe, expect, it } from "vitest";
import { SensitiveThrottle, sensitiveKind } from "./sensitive.decorators.js";

function contextFor(handler: () => unknown): ExecutionContext {
  return { getHandler: () => handler, getClass: () => Object } as unknown as ExecutionContext;
}

function marked(...decorators: MethodDecorator[]): () => unknown {
  const handler = (): unknown => undefined;
  const descriptor = { value: handler };
  for (const decorator of decorators) decorator({}, "handler", descriptor);
  return handler;
}

describe("SensitiveThrottle", () => {
  it("defaults to the shared limit and tags credential routes for the per-IP login throttler", () => {
    expect(sensitiveKind(contextFor(marked(SensitiveThrottle())))).toBe("default");
    expect(sensitiveKind(contextFor(marked(SensitiveThrottle("credentials"))))).toBe("credentials");
    expect(sensitiveKind(contextFor(marked()))).toBeUndefined();
  });
});
