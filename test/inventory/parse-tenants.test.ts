import { describe, expect, it } from "vitest";
import { countSubdomainCallsIndependently, readTenantGates, tenantNameOf } from "../../tools/inventory/parse-tenants.ts";

const fixture = `<?php
function check_subdomain($subdomain = []) { return true; }
class Customer extends MY_Controller {
  public function view() {
    $zero_bypass = check_subdomain(['paraiso','parasio','local']);
    if(!check_subdomain(['fp'])){ return; }
    // if(check_subdomain(['retired'])){}
    if(IS_VRIO){ $x = 1; }
    $enforce = !check_subdomain($allowed) || check_subdomain(LEGACY_API_ALLOWED_SUBDOMAINS);
  }
  public function settings() {
    if(IS_FLEXPAY && ENVIRONMENT === 'production'){ }
    if(in_array(ENVIRONMENT, ['staging', 'demo'])){ }
    if($_SERVER['HTTP_HOST'] == 'reporting.quickbox.com'){ }
    $label = 'IS_VRIO_UI';
    define('IS_DEMO', ENVIRONMENT === 'demo');
  }
}
`;

describe("tenant gates", () => {
  const gates = readTenantGates("controllers/Customer.php", fixture);

  it("reads named-merchant, interface, environment and host gates with their names and negation", () => {
    expect(gates.map((gate) => [gate.enclosingFunction, gate.kind, gate.gate, gate.names.join(" "), gate.negated])).toEqual([
      ["view", "named merchant", "check_subdomain", "paraiso parasio local", false],
      ["view", "named merchant", "check_subdomain", "fp", true],
      ["view", "interface", "IS_VRIO", "", false],
      ["view", "named merchant", "check_subdomain", "(variable $allowed)", true],
      ["view", "named merchant", "check_subdomain", "(constant LEGACY_API_ALLOWED_SUBDOMAINS)", false],
      ["settings", "named merchant", "IS_FLEXPAY", "flexpay", false],
      ["settings", "environment", "ENVIRONMENT", "production", false],
      ["settings", "environment", "ENVIRONMENT", "staging demo", false],
      ["settings", "named merchant", "HTTP_HOST", "reporting.quickbox.com", false],
      ["settings", "environment", "ENVIRONMENT", "demo", false],
    ]);
  });

  it("is caught by the independent count when a parser drops a call", () => {
    const calls = gates.filter((gate) => gate.gate === "check_subdomain").length;
    expect(countSubdomainCallsIndependently(fixture)).toBe(4);
    expect(calls).toBe(4);
    expect(calls - 1).not.toBe(countSubdomainCallsIndependently(fixture));
  });

  it("maps hosts to the merchant they belong to", () => {
    expect(tenantNameOf("connect.flexpay.io")).toBe("flexpay");
    expect(tenantNameOf("qbops.sublytics.com")).toBe("quickbox");
    expect(tenantNameOf("reporting.quickbox.com")).toBe("quickbox");
    expect(tenantNameOf("crm.vrio.app")).toBe("crm");
    expect(tenantNameOf("Shakerspoon")).toBe("shakerspoon");
  });
});
