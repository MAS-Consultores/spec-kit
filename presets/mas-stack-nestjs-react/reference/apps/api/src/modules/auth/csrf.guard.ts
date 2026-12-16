import {
  type CanActivate,
  type ExecutionContext,
  ForbiddenException,
  Injectable,
} from "@nestjs/common";
import { ConfigService } from "@nestjs/config";
import { Reflector } from "@nestjs/core";
import { configString } from "../../config/read.js";
import { SKIP_CSRF } from "./auth.decorators.js";
import { guardedRequest, hasHandlerFlag } from "./guarded-request.guard.js";
import { SessionCookies } from "./session-cookies.service.js";
import type { SessionRequest } from "./session.token.js";

/**
 * Cookie mutations need the csrf-csrf double-submit token and must not come from another site.
 * With the Vite proxy (`CORS_ORIGIN` empty) the browser's `Sec-Fetch-Site` is the origin check.
 * The cross-site check runs before the `@Public()` shortcut: login is public and writes the session
 * cookies, so a cross-site form POST must not plant a session (login CSRF). A public handler only
 * skips the token check, because it has no session token yet. `@SkipCsrf()` is the Bearer exemption.
 */
@Injectable()
export class CsrfGuard implements CanActivate {
  private readonly safeMethods: ReadonlySet<string> = new Set(["GET", "HEAD", "OPTIONS"]);
  private readonly origins: readonly string[];

  constructor(
    private readonly reflector: Reflector,
    private readonly cookies: SessionCookies,
    config: ConfigService,
  ) {
    this.origins = configString(config, "CORS_ORIGIN")
      .split(",")
      .map((origin) => origin.trim())
      .filter((origin) => origin.length > 0);
  }

  canActivate(context: ExecutionContext): boolean {
    if (context.getType<string>() !== "http" || hasHandlerFlag(this.reflector, context, SKIP_CSRF)) {
      return true;
    }
    const request = context.switchToHttp().getRequest<SessionRequest>();
    if (this.safeMethods.has(request.method)) return true;
    if (this.crossSite(request)) throw new ForbiddenException();
    // @Public() (login, refresh): no session token to bind the csrf-csrf token to yet.
    if (guardedRequest(this.reflector, context) === null) return true;
    if (!this.cookies.csrfValid(request)) throw new ForbiddenException();
    return true;
  }

  private crossSite(request: SessionRequest): boolean {
    if (request.header("sec-fetch-site") === "cross-site") return true;
    const origin = request.header("origin");
    return origin !== undefined && this.origins.length > 0 && !this.origins.includes(origin);
  }
}
