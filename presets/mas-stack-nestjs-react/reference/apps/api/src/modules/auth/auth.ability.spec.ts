import { describe, expect, it } from "vitest";
import { createAppAbility, permissionRule } from "./auth.ability.js";

// specs/001-authenticated-session FR-003: la ability de CASL concede exactamente los permisos de la sesión.
describe("createAppAbility", () => {
  it("grants the action on the subject that a permission code names", () => {
    const ability = createAppAbility(["records:read"]);
    expect(ability.can("read", "records")).toBe(true);
  });

  it("does not grant another action or the same action on another subject", () => {
    const ability = createAppAbility(["records:read"]);
    expect(ability.can("write", "records")).toBe(false);
    expect(ability.can("read", "audits")).toBe(false);
  });

  it("grants nothing to a session without permissions", () => {
    expect(createAppAbility([]).can("read", "records")).toBe(false);
  });
});

describe("permissionRule", () => {
  it("splits resource:action into subject and action", () => {
    expect(permissionRule("audits:export")).toEqual({ subject: "audits", action: "export" });
  });

  it("rejects codes that are not resource:action", () => {
    for (const code of ["", "records", ":read", "records:", "a:b:c"]) {
      expect(() => permissionRule(code)).toThrow(/Invalid permission code/);
    }
  });
});
