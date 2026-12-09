import { Body, Controller, Get, Post, Req, Res } from "@nestjs/common";
import type { Request, Response } from "express";
import { Audit } from "../audit/index.js";
import { SensitiveThrottle } from "../throttle/index.js";
import { AuthService } from "./auth.service.js";
import { AllowRestrictedSession, Authenticated, Public } from "./auth.decorators.js";
import type { AccessPayload } from "./jwt-auth.guard.js";

@Controller("auth")
export class AuthController {
  constructor(private readonly auth: AuthService) {}

  @Public()
  @Post("login")
  @SensitiveThrottle("credentials")
  @Audit("auth.login")
  login(
    @Body() body: unknown,
    @Req() request: Request & { id?: string },
    @Res({ passthrough: true }) res: Response,
  ): Promise<{ csrfToken: string }> {
    const requestId = typeof request.id === "string" ? request.id : "unavailable";
    return this.auth.login(body, { req: request, res }, requestId);
  }

  @Public()
  @Post("refresh")
  @SensitiveThrottle()
  @Audit("auth.refresh")
  refresh(
    @Req() request: Request,
    @Res({ passthrough: true }) res: Response,
  ): Promise<{ csrfToken: string }> {
    return this.auth.refresh(request, res);
  }

  @Authenticated()
  @AllowRestrictedSession()
  @Post("logout")
  @SensitiveThrottle()
  @Audit("auth.logout")
  logout(
    @Req() request: Request & { user?: AccessPayload },
    @Res({ passthrough: true }) res: Response,
  ): Promise<void> {
    return this.auth.logout(request.user?.sub ?? "", res);
  }

  @Authenticated()
  @AllowRestrictedSession()
  @Get("me")
  @SensitiveThrottle()
  me(@Req() request: Request & { user?: AccessPayload }): { sub: string } {
    return { sub: request.user?.sub ?? "" };
  }
}
