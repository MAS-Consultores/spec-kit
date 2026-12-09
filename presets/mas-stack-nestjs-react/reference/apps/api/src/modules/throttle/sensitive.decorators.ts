import { SetMetadata, type ExecutionContext } from "@nestjs/common";
import { Reflector } from "@nestjs/core";

const SENSITIVE_ROUTE = "mas:sensitive-route";

/**
 * `default`: auth, recovery, AI and upload routes, under the global LOGIN_THROTTLE_LIMIT.
 * `credentials`: routes that check a password (login). They also get the stricter
 * per-IP LOGIN_IP_THROTTLE_LIMIT throttler, which only counts requests to these routes.
 */
export type SensitiveKind = "default" | "credentials";

/** Name of the throttler that only runs on `SensitiveThrottle("credentials")` routes. */
export const CREDENTIALS_THROTTLER = "credentials";

const reflector = new Reflector();

/**
 * Marks auth, recovery, AI, and upload routes.
 * The global ThrottlerGuard still applies LOGIN_THROTTLE_LIMIT from the Zod config.
 * A @Throttle() override would ignore that value, so the skeleton uses this marker instead.
 * `SensitiveThrottle("credentials")` adds the per-IP credential limit (the login uses it).
 */
export function SensitiveThrottle(kind: SensitiveKind = "default"): MethodDecorator {
  return SetMetadata(SENSITIVE_ROUTE, kind);
}

/** What `SensitiveThrottle` marked on the handler, or `undefined` for an unmarked route. */
export function sensitiveKind(context: ExecutionContext): SensitiveKind | undefined {
  const value: unknown = reflector.get(SENSITIVE_ROUTE, context.getHandler());
  if (value === "credentials" || value === "default") return value;
  return value === true ? "default" : undefined;
}
