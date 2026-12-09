import {
  type CanActivate,
  type ExecutionContext,
  ForbiddenException,
  Injectable,
  UnauthorizedException,
} from "@nestjs/common";
import { Reflector } from "@nestjs/core";
import { createAppAbility, permissionRule } from "./auth.ability.js";
import { AUTHENTICATED, CAN_KEY } from "./auth.decorators.js";
import { guardedRequest } from "./guarded-request.guard.js";
import type { SessionRequest } from "./session.token.js";

@Injectable()
export class PermissionsGuard implements CanActivate {
  constructor(private readonly reflector: Reflector) {}

  canActivate(context: ExecutionContext): boolean {
    const request = guardedRequest(this.reflector, context);
    if (request !== null) {
      this.enforce(request, context);
    }
    return true;
  }

  private enforce(request: SessionRequest, context: ExecutionContext): void {
    const required = this.reflector.get<string | undefined>(CAN_KEY, context.getHandler());
    const isAuthenticated = this.reflector.get<boolean | undefined>(AUTHENTICATED, context.getHandler());
    if (isAuthenticated === true && request.user === undefined) {
      throw new UnauthorizedException();
    }
    if (required === undefined || required.length === 0) return;
    const { action, subject } = permissionRule(required);
    // CASL is the stack's authorization engine: the ability decides, not a list lookup.
    const ability = createAppAbility(request.user?.scopes ?? []);
    if (ability.cannot(action, subject)) throw new ForbiddenException();
  }
}
