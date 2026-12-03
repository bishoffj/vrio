import { removeCommentsIndependently } from "./parse-sublytics.ts";

export type GateKind = "named merchant" | "interface" | "environment" | "domain";

export interface TenantGate {
  readonly sourceFile: string;
  readonly enclosingFunction: string;
  readonly line: number;
  readonly kind: GateKind;
  readonly gate: string;
  readonly names: readonly string[];
  readonly negated: boolean;
  readonly condition: string;
}

const flagKinds: ReadonlyMap<string, GateKind> = new Map([
  ["IS_FLEXPAY", "named merchant"],
  ["IS_QUICKBOX", "named merchant"],
  ["IS_VRIO", "interface"],
  ["IS_DEMO", "environment"],
  ["IS_PROD_TESTING", "environment"],
  ["IS_VRIO_DOMAIN", "domain"],
  ["IS_SUBLYTICS", "domain"],
]);

const flagPattern = /(?<!['"A-Za-z0-9_])(IS_FLEXPAY|IS_QUICKBOX|IS_VRIO_DOMAIN|IS_VRIO|IS_DEMO|IS_PROD_TESTING|IS_SUBLYTICS)(?![A-Za-z0-9_'"])/g;
const subdomainCallPattern = /(?<![A-Za-z0-9_])check_subdomain\(\s*(\[[^\]]*\]|[A-Z][A-Z0-9_]*|\$\w+)\s*\)/g;
const environmentPattern = /(?<![A-Za-z0-9_'"])ENVIRONMENT(?![A-Za-z0-9_'"])/g;
const hostComparisonPattern = /HTTP_HOST['"]\]\s*(?:===?|!==?)\s*['"]([^'"]+)['"]/g;

function literals(text: string): string[] {
  return [...text.matchAll(/['"]([A-Za-z0-9_.-]+)['"]/g)].map((match) => match[1] ?? "");
}

export function countSubdomainCallsIndependently(source: string): number {
  const live = removeCommentsIndependently(source);
  return live.split("check_subdomain(").length - 1 - (live.match(/function\s+check_subdomain\(/g) ?? []).length;
}

export function readTenantGates(sourceFile: string, source: string): TenantGate[] {
  const live = removeCommentsIndependently(source);
  const lines = live.split("\n");
  const lineStarts: number[] = [0];
  for (let index = 0; index < live.length; index += 1) {
    if (live[index] === "\n") {
      lineStarts.push(index + 1);
    }
  }
  const lineOf = (position: number): number => {
    let low = 0;
    let high = lineStarts.length - 1;
    while (low < high) {
      const middle = Math.ceil((low + high) / 2);
      if ((lineStarts[middle] ?? 0) <= position) {
        low = middle;
      } else {
        high = middle - 1;
      }
    }
    return low + 1;
  };
  const functions = [...live.matchAll(/function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)].map((match) => ({ position: match.index, name: match[1] ?? "" }));
  const functionAt = (position: number): string => functions.filter((entry) => entry.position < position).at(-1)?.name ?? "(file level)";
  const negatedAt = (position: number): boolean => /!\s*$/.test(live.slice(Math.max(0, position - 3), position));
  const conditionAt = (position: number): string => (lines[lineOf(position) - 1] ?? "").trim().replace(/\s+/g, " ").slice(0, 200);
  const gates: TenantGate[] = [];
  const add = (position: number, kind: GateKind, gate: string, names: string[]): void => {
    gates.push({ sourceFile, enclosingFunction: functionAt(position), line: lineOf(position), kind, gate, names, negated: negatedAt(position), condition: conditionAt(position) });
  };
  for (const match of live.matchAll(subdomainCallPattern)) {
    const argument = match[1] ?? "";
    add(
      match.index,
      "named merchant",
      "check_subdomain",
      argument.startsWith("[") ? literals(argument) : argument.startsWith("$") ? [`(variable ${argument})`] : [`(constant ${argument})`],
    );
  }
  for (const match of live.matchAll(flagPattern)) {
    const flag = match[1] ?? "";
    add(match.index, flagKinds.get(flag) ?? "environment", flag, flag === "IS_FLEXPAY" ? ["flexpay"] : flag === "IS_QUICKBOX" ? ["quickbox"] : []);
  }
  for (const match of live.matchAll(environmentPattern)) {
    const after = live.slice(match.index, match.index + 120);
    const compared = /^ENVIRONMENT\s*(?:===?|!==?)\s*['"]([A-Za-z0-9_]+)['"]/.exec(after)?.[1];
    const before = live.slice(Math.max(0, match.index - 12), match.index);
    const listed = /in_array\(\s*$/.test(before) ? literals(/^ENVIRONMENT\s*,\s*(\[[^\]]*\])/.exec(after)?.[1] ?? "") : [];
    add(match.index, "environment", "ENVIRONMENT", compared === undefined ? listed : [compared]);
  }
  for (const match of live.matchAll(hostComparisonPattern)) {
    add(match.index, "named merchant", "HTTP_HOST", [match[1] ?? ""]);
  }
  return gates.sort((left, right) => left.line - right.line);
}

export function tenantNameOf(raw: string): string {
  const name = raw.toLowerCase();
  if (!name.includes(".")) {
    return name;
  }
  if (name.includes("flexpay")) {
    return "flexpay";
  }
  if (name.includes("quickbox") || name.startsWith("qbops.")) {
    return "quickbox";
  }
  return name.split(".")[0] ?? name;
}

export const environmentNames: ReadonlySet<string> = new Set([
  "local",
  "locald",
  "demo",
  "demo2",
  "staging",
  "staging2",
  "preview",
  "admin",
  "crm",
  "crm2",
  "serverless",
  "development",
  "developer",
  "production",
  "testing",
]);
