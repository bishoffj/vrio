export interface ApiRoute {
  readonly function: string;
  readonly handler: string;
  readonly event: string;
  readonly path: string;
  readonly method: string;
}

export function readTemplateRoutes(template: string): ApiRoute[] {
  const routes: ApiRoute[] = [];
  let resource = "";
  let handler = "";
  let event = "";
  let isApi = false;
  let path = "";
  const flush = (): void => {
    if (isApi && path !== "") {
      routes.push({ function: resource, handler, event, path, method: pendingMethod });
    }
    isApi = false;
    path = "";
    pendingMethod = "";
  };
  let pendingMethod = "";
  for (const line of template.split("\n")) {
    const resourceMatch = /^ {2}([A-Za-z0-9]+):\s*$/.exec(line);
    if (resourceMatch !== null) {
      flush();
      resource = resourceMatch[1] ?? "";
      handler = "";
      continue;
    }
    const handlerMatch = /^\s+Handler:\s*(\S+)/.exec(line);
    if (handlerMatch !== null) {
      handler = handlerMatch[1] ?? "";
      continue;
    }
    const eventMatch = /^ {8}([A-Za-z0-9]+):\s*$/.exec(line);
    if (eventMatch !== null) {
      flush();
      event = eventMatch[1] ?? "";
      continue;
    }
    if (/^\s+Type:\s*Api\b/.test(line)) {
      isApi = true;
      continue;
    }
    const pathMatch = /^\s+Path:\s*(\S+)/.exec(line);
    if (pathMatch !== null) {
      path = pathMatch[1] ?? "";
      continue;
    }
    const methodMatch = /^\s+Method:\s*(\S+)/.exec(line);
    if (methodMatch !== null) {
      pendingMethod = (methodMatch[1] ?? "").toUpperCase();
    }
  }
  flush();
  return routes;
}

export function countApiEventsIndependently(template: string): number {
  return [...template.matchAll(/^\s+Type:\s*Api\b/gm)].length;
}

export interface ForwardAssignment {
  readonly sourceFile: string;
  readonly url: string;
  readonly resource: string;
  readonly method: string;
}

function stripJavaScriptComments(source: string): string {
  return source.replace(/'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`|\/\*[\s\S]*?\*\/|\/\/[^\n]*/g, (token) =>
    token.startsWith("/") ? "" : token,
  );
}

export function readForwardAssignments(sourceFile: string, source: string): ForwardAssignment[] {
  const live = stripJavaScriptComments(source);
  const assignments: ForwardAssignment[] = [];
  for (const match of live.matchAll(/settings\.url\s*=\s*["'`](\/[A-Za-z0-9_/]*)/g)) {
    const before = live.slice(Math.max(0, match.index - 700), match.index);
    const lastFunction = Math.max(before.lastIndexOf("function "), before.lastIndexOf("=>"));
    const scope = lastFunction === -1 ? before : before.slice(lastFunction);
    const branchLines = scope.split("\n").filter((line) => /\bif\s*\(.*\)\s*\{\s*$/.test(line) || /\belse\s*\{\s*$/.test(line));
    const lastBranch = branchLines.at(-1) ?? "";
    const condition = /\bif\s*\((.*)\)\s*\{\s*$/.exec(lastBranch)?.[1] ?? "";
    assignments.push({
      sourceFile,
      url: (match[1] ?? "").replace(/\/$/, ""),
      resource: /event\??\.resource\s*===\s*["']([^"']+)["']/.exec(condition)?.[1] ?? "",
      method: /httpMethod\s*===\s*["']([A-Z]+)["']/.exec(condition)?.[1] ?? "",
    });
  }
  return assignments;
}

export function countForwardAssignmentsIndependently(source: string): number {
  return [...stripJavaScriptComments(source).matchAll(/settings\.url\s*=(?!=)/g)].length;
}

export function requiredLibraries(source: string): string[] {
  return [...source.matchAll(/require\(\s*["']\.\.\/lib\/([A-Za-z0-9_]+)["']\s*\)/g)].map((match) => `lib/${match[1] ?? ""}.js`);
}

export function sublyticsEndpointOf(url: string): string {
  const [controller = "", method = "index"] = url.replace(/^\//, "").split("/");
  return `${controller.toLowerCase()}/${(method || "index").toLowerCase()}`;
}

export interface SchemaField {
  readonly path: string;
  readonly type: string;
  readonly required: boolean;
}

type JsonValue = null | boolean | number | string | JsonValue[] | { [key: string]: JsonValue };

function objectOf(value: JsonValue | undefined): Record<string, JsonValue> {
  return value !== null && value !== undefined && typeof value === "object" && !Array.isArray(value) ? value : {};
}

export function readSchemaFields(schemaText: string, depthLimit = 4): SchemaField[] {
  const fields: SchemaField[] = [];
  const walk = (schema: JsonValue | undefined, prefix: string, depth: number): void => {
    const node = objectOf(schema);
    for (const part of Array.isArray(node.allOf) ? node.allOf : []) {
      walk(part, prefix, depth);
    }
    for (const part of Array.isArray(node.oneOf) ? node.oneOf : Array.isArray(node.anyOf) ? node.anyOf : []) {
      walk(part, prefix, depth);
    }
    if (node.items !== undefined && !Array.isArray(node.items)) {
      walk(node.items, `${prefix}[]`, depth);
    }
    const required = new Set((Array.isArray(node.required) ? node.required : []).filter((entry): entry is string => typeof entry === "string"));
    for (const [name, child] of Object.entries(objectOf(node.properties))) {
      const childNode = objectOf(child);
      const type = Array.isArray(childNode.type)
        ? childNode.type.filter((entry): entry is string => typeof entry === "string").join("|")
        : typeof childNode.type === "string"
          ? childNode.type
          : childNode.allOf !== undefined
            ? "object"
            : "";
      const path = prefix === "" ? name : `${prefix}.${name}`;
      fields.push({ path, type, required: required.has(name) });
      if (depth < depthLimit) {
        walk(child, path, depth + 1);
      }
    }
  };
  walk(JSON.parse(schemaText) as JsonValue, "", 1);
  return fields;
}

export function isMoneyLikeField(path: string, type = "string"): boolean {
  const leaf = (path.split(".").at(-1) ?? "").replace(/\[\]$/, "");
  return /^(string|number|integer)(\|null)?$/.test(type) && /(?:^|_)(total|price|amount|tax|subtotal|fee|fees|cost|balance|shipping|discount)(?:_usd)?$/i.test(leaf);
}
