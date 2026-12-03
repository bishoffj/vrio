import { removeCommentsIndependently } from "./parse-sublytics.ts";

export interface SpecOperation {
  readonly path: string;
  readonly verb: string;
  readonly controller: string;
  readonly method: string;
  readonly operationId: string;
  readonly tags: readonly string[];
  readonly parameters: readonly string[];
  readonly requestFields: readonly string[];
  readonly responseFields: readonly string[];
}

const verbs = ["get", "post", "put", "patch", "delete"] as const;

type Json = null | boolean | number | string | Json[] | { [key: string]: Json };

function asObject(value: Json | undefined): Record<string, Json> {
  return value !== null && value !== undefined && typeof value === "object" && !Array.isArray(value) ? value : {};
}

function asArray(value: Json | undefined): Json[] {
  return Array.isArray(value) ? value : [];
}

function asString(value: Json | undefined): string {
  return typeof value === "string" ? value : "";
}

function propertiesOf(schema: Json | undefined, definitions: Record<string, Json>, seen: ReadonlySet<string> = new Set()): Map<string, Json> {
  const object = asObject(schema);
  const reference = asString(object.$ref);
  if (reference !== "") {
    const name = reference.split("/").at(-1) ?? "";
    return seen.has(name) ? new Map<string, Json>() : propertiesOf(definitions[name], definitions, new Set([...seen, name]));
  }
  if (asString(object.type) === "array") {
    return propertiesOf(object.items, definitions, seen);
  }
  const merged = new Map<string, Json>();
  for (const part of asArray(object.allOf)) {
    for (const [key, value] of propertiesOf(part, definitions, seen)) {
      merged.set(key, value);
    }
  }
  for (const [key, value] of Object.entries(asObject(object.properties))) {
    merged.set(key, value);
  }
  return merged;
}

function responseFields(schema: Json | undefined, definitions: Record<string, Json>): string[] {
  const top = propertiesOf(schema, definitions);
  const fields = [...top.keys()];
  const data = top.get("data");
  if (data === undefined) {
    return fields;
  }
  for (const [record, recordSchema] of propertiesOf(data, definitions)) {
    const inner = [...propertiesOf(recordSchema, definitions).keys()];
    fields.push(...(inner.length === 0 ? [`data.${record}`] : inner.map((field) => `data.${record}.${field}`)));
  }
  return fields;
}

function schemaFields(schema: Json | undefined, definitions: Record<string, Json>, seen: ReadonlySet<string> = new Set()): string[] {
  const object = asObject(schema);
  const reference = asString(object.$ref);
  if (reference !== "") {
    const name = reference.split("/").at(-1) ?? "";
    return seen.has(name) ? [] : schemaFields(definitions[name], definitions, new Set([...seen, name]));
  }
  if (asString(object.type) === "array") {
    return schemaFields(object.items, definitions, seen);
  }
  const all = asArray(object.allOf).flatMap((part) => schemaFields(part, definitions, seen));
  return [...all, ...Object.keys(asObject(object.properties))];
}

export function controllerAndMethodOf(path: string, aliases: ReadonlyMap<string, string>): { controller: string; method: string } {
  const segments = path.split("/").filter((segment) => segment !== "" && !segment.startsWith("{"));
  const raw = (segments[0] ?? "").toLowerCase();
  if (segments.length === 1 && (raw === "authenticate" || raw === "status")) {
    return { controller: "api", method: raw };
  }
  return { controller: aliases.get(raw) ?? raw, method: (segments[1] ?? "index").toLowerCase() };
}

export function readSpecOperations(specText: string, aliases: ReadonlyMap<string, string>): SpecOperation[] {
  const spec = asObject(JSON.parse(specText) as Json);
  const definitions = asObject(spec.definitions);
  const sharedParameters = asObject(spec.parameters);
  const resolveParameter = (parameter: Json): Record<string, Json> => {
    const object = asObject(parameter);
    const reference = asString(object.$ref);
    return reference === "" ? object : asObject(sharedParameters[reference.split("/").at(-1) ?? ""]);
  };
  const operations: SpecOperation[] = [];
  for (const [path, item] of Object.entries(asObject(spec.paths))) {
    const pathItem = asObject(item);
    for (const verb of verbs) {
      if (!(verb in pathItem)) {
        continue;
      }
      const operation = asObject(pathItem[verb]);
      const parameters = [...asArray(pathItem.parameters), ...asArray(operation.parameters)].map(resolveParameter);
      const body = parameters.find((parameter) => asString(parameter.in) === "body");
      const success = asObject(asObject(operation.responses)["200"]);
      operations.push({
        path,
        verb,
        ...controllerAndMethodOf(path, aliases),
        operationId: asString(operation.operationId),
        tags: asArray(operation.tags).map(asString),
        parameters: parameters
          .filter((parameter) => asString(parameter.in) !== "body")
          .map((parameter) => `${asString(parameter.name)} (${asString(parameter.in)}${parameter.required === true ? ", required" : ""})`),
        requestFields: [
          ...schemaFields(body?.schema, definitions),
          ...parameters.filter((parameter) => asString(parameter.in) === "formData").map((parameter) => asString(parameter.name)),
        ],
        responseFields: responseFields(success.schema, definitions),
      });
    }
  }
  return operations;
}

export function countSpecOperationsIndependently(specText: string): number {
  const spec = asObject(JSON.parse(specText) as Json);
  return Object.values(asObject(spec.paths)).reduce<number>(
    (total, item) => total + Object.keys(asObject(item)).filter((key) => /^(get|post|put|patch|delete)$/.test(key)).length,
    0,
  );
}

export interface LegacyAllowlist {
  readonly endpoints: ReadonlyMap<string, readonly string[]>;
  readonly aliases: ReadonlyMap<string, string>;
  readonly subdomains: readonly string[];
}

function bracketAfter(source: string, marker: RegExp): string {
  const match = marker.exec(source);
  if (match === null) {
    return "";
  }
  const open = source.indexOf("[", match.index + match[0].length - 1);
  let depth = 0;
  for (let index = open; index < source.length; index += 1) {
    const character = source[index];
    if (character === "'" || character === '"') {
      let end = index + 1;
      while (end < source.length && source[end] !== character) {
        end += source[end] === "\\" ? 2 : 1;
      }
      index = end;
    } else if (character === "[") {
      depth += 1;
    } else if (character === "]") {
      depth -= 1;
      if (depth === 0) {
        return source.slice(open + 1, index);
      }
    }
  }
  return "";
}

export function readLegacyAllowlist(apiControllerSource: string, constantsSource: string): LegacyAllowlist {
  const live = removeCommentsIndependently(apiControllerSource);
  const endpointBlock = bracketAfter(live, /\$legacy_endpoints\s*=\s*\[/);
  const endpoints = new Map<string, string[]>();
  for (const controllerMatch of endpointBlock.matchAll(/'([A-Za-z0-9_]+)'\s*=>\s*\[((?:[^[\]]|\[[^\]]*\])*)\]/g)) {
    for (const methodMatch of (controllerMatch[2] ?? "").matchAll(/'([A-Za-z0-9_]+)'\s*=>\s*\[([^\]]*)\]/g)) {
      endpoints.set(
        `${controllerMatch[1] ?? ""}/${methodMatch[1] ?? ""}`,
        [...(methodMatch[2] ?? "").matchAll(/'([A-Za-z_]+)'/g)].map((verb) => verb[1] ?? ""),
      );
    }
  }
  const aliasBlock = bracketAfter(live, /\$legacy_aliases\s*=\s*\[/);
  const aliases = new Map([...aliasBlock.matchAll(/'([A-Za-z0-9_]+)'\s*=>\s*'([A-Za-z0-9_]+)'/g)].map((match) => [match[1] ?? "", match[2] ?? ""]));
  const subdomainBlock = bracketAfter(removeCommentsIndependently(constantsSource), /define\(\s*'LEGACY_API_ALLOWED_SUBDOMAINS'\s*,\s*\[/);
  return { endpoints, aliases, subdomains: [...subdomainBlock.matchAll(/'([A-Za-z0-9_-]+)'/g)].map((match) => match[1] ?? "") };
}

export function countAllowlistEntriesIndependently(apiControllerSource: string): number {
  const live = removeCommentsIndependently(apiControllerSource);
  const block = bracketAfter(live, /\$legacy_endpoints\s*=\s*\[/);
  return [...block.matchAll(/=>\s*\[\s*'(?:get|post|put|patch|delete|api_token)'/g)].length;
}
