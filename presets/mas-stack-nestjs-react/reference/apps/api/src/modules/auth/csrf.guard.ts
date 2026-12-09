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
    const request = guardedRequest(this.reflector, context);
    if (request === null || hasHandlerFlag(this.reflector, context, SKIP_CSRF) || this.safeMethods.has(request.method)) {
      return true;
    }
    if (this.crossSite(request) || !this.cookies.csrfValid(request)) throw new ForbiddenException();
    return true;
  }

  private crossSite(request: SessionRequest): boolean {
    if (request.header("sec-fetch-site") === "cross-site") return true;
    const origin = request.header("origin");
    return origin !== undefined && this.origins.length > 0 && !this.origins.includes(origin);
  }
}
