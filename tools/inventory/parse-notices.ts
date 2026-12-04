import { removeCommentsIndependently } from "./parse-sublytics.ts";
import { functionSpans } from "./parse-batch.ts";

export function readPlaceholderLiterals(source: string): Map<string, number> {
  const counts = new Map<string, number>();
  for (const match of removeCommentsIndependently(source).matchAll(/'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"/g)) {
    const token = /^['"]\{([a-z][a-z0-9_]*)\}['"]$/.exec(match[0])?.[1];
    if (token !== undefined) {
      counts.set(token, (counts.get(token) ?? 0) + 1);
    }
  }
  return counts;
}

export function countPlaceholderLiteralsIndependently(source: string): number {
  return [...removeCommentsIndependently(source).matchAll(/['"]\{[a-z][a-z0-9_]*\}['"]/g)].length;
}

export function readTemplatePlaceholders(template: string): Set<string> {
  return new Set([...template.matchAll(/\{([a-z][a-z0-9_]*)\}/g)].map((match) => match[1] ?? ""));
}

export function placeholderGroup(name: string): string {
  return name.replace(/_/g, "");
}

export function hasDynamicTrackingPlaceholders(source: string): boolean {
  return /\$find\[\]\s*=\s*"\{"\s*\.\s*\$t\s*\.\s*"\}"/.test(removeCommentsIndependently(source)) || /"\{tracking"\s*\.\s*\$i\s*\.\s*"\}"/.test(source);
}

export interface PostbackCall {
  readonly function: string;
  readonly line: number;
  readonly urlSettings: readonly string[];
  readonly placeholders: readonly string[];
}

export function readPostbackCalls(source: string): PostbackCall[] {
  const live = removeCommentsIndependently(source);
  return functionSpans(live)
    .filter((span) => /postback_request\(/.test(live.slice(span.start, span.end)) && span.name !== "postback_request")
    .map((span) => {
      const body = live.slice(span.start, span.end);
      return {
        function: span.name,
        line: live.slice(0, span.start).split("\n").length,
        urlSettings: [...new Set([...body.matchAll(/([a-z][a-z0-9_]*postback_url)\b/g)].map((match) => match[1] ?? ""))],
        placeholders: [...readPlaceholderLiterals(body).keys()],
      };
    });
}

export function countPostbackCallersIndependently(source: string): number {
  const live = removeCommentsIndependently(source);
  return functionSpans(live).filter((span) => span.name !== "postback_request" && live.slice(span.start, span.end).includes("postback_request(")).length;
}

export function readDataKeyAssignments(source: string, names: ReadonlySet<string>): Set<string> {
  const live = removeCommentsIndependently(source);
  const found = new Set<string>();
  for (const match of live.matchAll(/(?:['"]([a-z][a-z0-9_]*)['"]\s*=>|\[\s*['"]([a-z][a-z0-9_]*)['"]\s*\]\s*=(?!=))/g)) {
    const name = match[1] ?? match[2] ?? "";
    if (names.has(name)) {
      found.add(name);
    }
  }
  return found;
}

export function readLookupValues(dump: string, table: string): Map<number, string> {
  const block = new RegExp(`INSERT INTO \`${table}\` VALUES\\s*([\\s\\S]*?);`).exec(dump)?.[1] ?? "";
  return new Map([...block.matchAll(/\((\d+),'([^']+)'/g)].map((match) => [Number(match[1]), match[2] ?? ""]));
}
