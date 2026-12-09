import type { ExecutionContext } from "@nestjs/common";

/** Request fields that the session guards read. */
export interface GuardRequest {
  method: string;
  originalUrl: string;
  cookies: Record<string, string>;
  headers: Record<string, string>;
  user?: { sub: string; scopes: string[]; csrf: string };
}

/**
 * Minimal HTTP `ExecutionContext` for guard unit tests; `header()` reads `headers` case-insensitively.
 * `target.controller` carries class-level metadata (for example the MCP controller's `@Public()`).
 */
export function guardContext(
  type: string,
  request: GuardRequest,
  target: (() => void) | { handler: () => void; controller: object },
): ExecutionContext {
  const { handler, controller } = typeof target === "function" ? { handler: target, controller: Object } : target;
  const full = { ...request, header: (name: string) => request.headers[name.toLowerCase()] };
  const stub = {
    getType: () => type,
    getHandler: () => handler,
    getClass: () => controller,
    getArgs: () => [],
    getArgByIndex: () => undefined,
    switchToRpc: () => ({}),
    switchToWs: () => ({}),
    switchToHttp: () => ({
      getRequest: () => full,
      getResponse: () => ({}),
      getNext: () => undefined,
    }),
  };
  return stub as unknown as ExecutionContext;
}
