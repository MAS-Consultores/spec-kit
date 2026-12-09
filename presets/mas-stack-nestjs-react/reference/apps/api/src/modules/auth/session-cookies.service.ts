import { Injectable } from "@nestjs/common";
import { ConfigService } from "@nestjs/config";
import { type CsrfRequestValidator, type CsrfTokenGenerator, doubleCsrf } from "csrf-csrf";
import type { CookieOptions, Request, Response } from "express";
import { configFlag, configString } from "../../config/read.js";
import { readCookie } from "../../http.js";
import type { AccessPayload } from "./session.token.js";

/**
 * Path the refresh cookie used before 1.4.5+mas.7. Browsers that still hold that copy get it
 * cleared on login, refresh and logout, so a stale value at a longer path is never sent first.
 */
export const LEGACY_REFRESH_COOKIE_PATH = "/api/v1/auth";
const LEGACY_SECURE_REFRESH = "__Secure-refresh_token";
export const CSRF_HEADER = "x-csrf-token";

export interface SessionCookieNames {
  access: string;
  refresh: string;
  csrf: string;
}

/**
 * `__Host-` needs `Secure`, `path=/` and no domain, so a sibling host cannot plant or shadow
 * the cookie with a `Domain` copy of the same name. All three cookies, refresh included, use it;
 * only `AuthService.refresh` reads the refresh cookie. Local HTTP development drops the prefix
 * (and `Secure`) but keeps the same `path=/` and host-only scope.
 */
export function sessionCookieNames(isSecure: boolean): SessionCookieNames {
  if (!isSecure) {
    return { access: "access_token", refresh: "refresh_token", csrf: "csrf_token" };
  }
  return { access: "__Host-access_token", refresh: "__Host-refresh_token", csrf: "__Host-csrf_token" };
}

export interface IssuedSession {
  access: string;
  refresh: string;
  csrfSession: string;
}

type CsrfRequest = Request & { user?: AccessPayload; csrfSession?: string };

/** The CSRF token is bound to the `csrf` claim of the access token (csrf-csrf session identifier). */
function csrfSessionOf(request: CsrfRequest): string {
  return request.csrfSession ?? request.user?.csrf ?? "";
}

/** The one place that names, writes and clears the session cookies. */
@Injectable()
export class SessionCookies {
  readonly names: SessionCookieNames;
  private readonly isSecure: boolean;
  private readonly generateCsrf: CsrfTokenGenerator;
  private readonly validateCsrf: CsrfRequestValidator;

  constructor(config: ConfigService) {
    this.isSecure = configFlag(config, "isCookieSecure");
    this.names = sessionCookieNames(this.isSecure);
    const secret = configString(config, "CSRF_SECRET");
    const csrf = doubleCsrf({
      getSecret: () => secret,
      getSessionIdentifier: (request) => csrfSessionOf(request as CsrfRequest),
      cookieName: this.names.csrf,
      cookieOptions: this.options("/"),
      getCsrfTokenFromRequest: (request) => request.header(CSRF_HEADER),
    });
    this.generateCsrf = csrf.generateCsrfToken;
    this.validateCsrf = csrf.validateRequest;
  }

  /** Writes access, refresh and CSRF cookies; returns the CSRF token the client sends back in the header. */
  issue(request: Request, response: Response, session: IssuedSession): string {
    response.cookie(this.names.access, session.access, this.options("/"));
    response.cookie(this.names.refresh, session.refresh, this.options("/"));
    Object.assign(request, { csrfSession: session.csrfSession });
    const token = this.generateCsrf(request, response, { overwrite: true });
    this.clearLegacyRefresh(response);
    return token;
  }

  clear(response: Response): void {
    response.clearCookie(this.names.access, this.options("/"));
    response.clearCookie(this.names.refresh, this.options("/"));
    response.clearCookie(this.names.csrf, this.options("/"));
    this.clearLegacyRefresh(response);
  }

  accessToken(request: object): string | undefined {
    return readCookie(request, this.names.access);
  }

  refreshToken(request: object): string | undefined {
    return readCookie(request, this.names.refresh);
  }

  csrfValid(request: Request): boolean {
    return this.validateCsrf(request);
  }

  /** Drops the pre-mas.7 refresh cookie (`__Secure-refresh_token`, or `refresh_token` over HTTP) at its old path. */
  private clearLegacyRefresh(response: Response): void {
    const legacy = this.isSecure ? LEGACY_SECURE_REFRESH : this.names.refresh;
    response.clearCookie(legacy, this.options(LEGACY_REFRESH_COOKIE_PATH));
  }

  private options(path: string): CookieOptions {
    return { httpOnly: true, sameSite: "lax", secure: this.isSecure, path };
  }
}
