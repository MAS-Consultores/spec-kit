import type { ExecutionContext } from "@nestjs/common";
import type { Reflector } from "@nestjs/core";
import { IS_PUBLIC } from "./auth.decorators.js";
import type { SessionRequest } from "./session.token.js";

export function hasHandlerFlag(reflector: Reflector, context: ExecutionContext, key: string): boolean {
  return reflector.getAllAndOverride<boolean | undefined>(key, [context.getHandler(), context.getClass()]) === true;
}

/**
 * The HTTP request a session guard has to check, or null when the guard does not apply:
 * a non-HTTP context or a handler (or controller) marked `@Public()`. The MCP controller is
 * public through the class decorators `McpModule.forRoot({ decorators })` applies; no guard reads the URL.
 */
export function guardedRequest(reflector: Reflector, context: ExecutionContext): SessionRequest | null {
  if (context.getType<string>() !== "http" || hasHandlerFlag(reflector, context, IS_PUBLIC)) {
    return null;
  }
  return context.switchToHttp().getRequest<SessionRequest>();
}
