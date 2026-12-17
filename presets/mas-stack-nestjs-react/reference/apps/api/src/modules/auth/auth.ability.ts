import { createPrismaAbility, type PrismaAbility } from "@casl/prisma";

const PERMISSION_SEPARATOR = ":";

/** A `resource:action` permission code as the CASL action and subject it names. */
export interface PermissionRule {
  action: string;
  subject: string;
}

/** `records:read` -> action `read` on subject `records`. Any other shape is a configuration error. */
export function permissionRule(permission: string): PermissionRule {
  const at = permission.indexOf(PERMISSION_SEPARATOR);
  if (at <= 0 || at === permission.length - 1 || permission.indexOf(PERMISSION_SEPARATOR, at + 1) !== -1) {
    throw new Error(`Invalid permission code "${permission}": expected resource:action`);
  }
  return { subject: permission.slice(0, at), action: permission.slice(at + 1) };
}

/** CASL ability over string actions and subjects, with Prisma conditions for record-level rules. */
export type AppAbility = PrismaAbility<[string, string]>;

/** The CASL ability of a session: one rule per permission code it holds. */
export function createAppAbility(permissions: readonly string[]): AppAbility {
  return createPrismaAbility(permissions.map(permissionRule));
}
