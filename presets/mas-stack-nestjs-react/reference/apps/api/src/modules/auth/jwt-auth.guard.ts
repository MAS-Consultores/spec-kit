import { type ExecutionContext, ForbiddenException, Injectable, UnauthorizedException } from "@nestjs/common";
import { Reflector } from "@nestjs/core";
import { AuthGuard } from "@nestjs/passport";
import { SessionLookup } from "./session.service.js";
import { ALLOW_RESTRICTED_SESSION } from "./auth.decorators.js";
import { guardedRequest, hasHandlerFlag } from "./guarded-request.guard.js";
import { type AccessPayload, accessTokenStillValid, type SessionRequest } from "./session.token.js";

export type { AccessPayload };

/** Passport `jwt` strategy (`JwtStrategy`), then the session stamp and the restricted-session rule. */
@Injectable()
export class JwtAuthGuard extends AuthGuard("jwt") {
  constructor(
    private readonly reflector: Reflector,
    private readonly sessions: SessionLookup,
  ) {
    super();
  }

  override async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = guardedRequest(this.reflector, context);
    if (request === null) {
      return true;
    }
    await super.canActivate(context);
    return this.acceptSession(request, hasHandlerFlag(this.reflector, context, ALLOW_RESTRICTED_SESSION));
  }

  override handleRequest<TUser = AccessPayload>(error: unknown, user: TUser | false): TUser {
    if (error !== null && error !== undefined) throw new UnauthorizedException();
    if (user === false || user === null || user === undefined) throw new UnauthorizedException();
    return user;
  }

  private async acceptSession(request: SessionRequest, isRestrictedAllowed: boolean): Promise<boolean> {
    const payload = request.user;
    if (payload === undefined) {
      throw new UnauthorizedException();
    }
    const stamp = await this.sessions.findStamp(payload.sub);
    if (stamp === null || !accessTokenStillValid(stamp, payload)) {
      throw new UnauthorizedException();
    }
    if (stamp.shouldChangePassword && !isRestrictedAllowed) {
      throw new ForbiddenException();
    }
    return true;
  }
}
