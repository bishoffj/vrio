export interface RoutableMethod {
  readonly controller: string;
  readonly method: string;
  readonly line: number;
  readonly applicationProgrammingInterfaceVerbs: readonly string[];
  readonly pages: readonly string[];
}

export type FieldKind = "form field" | "list column" | "search filter";

export interface FieldDefinition {
  readonly sourceFile: string;
  readonly enclosingFunction: string;
  readonly kind: FieldKind;
  readonly commentedOut: boolean;
  readonly field: string;
  readonly displayName: string;
  readonly inputType: string;
  readonly required: string;
  readonly adminOnly: string;
  readonly editable: string;
  readonly columnOffered: string;
  readonly columnDefault: string;
  readonly exportQuery: string;
  readonly query: string;
  readonly description: string;
  readonly declaredKeys: readonly string[];
  readonly line: number;
}

const functionPattern =
  /^\s*(public\s+|private\s+|protected\s+)?(static\s+)?function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/;
const fieldKeyPattern = /'field'\s*=>\s*/g;

export function listRoutableMethods(controller: string, source: string): RoutableMethod[] {
  const verbsByMethod = new Map<string, string[]>();
  for (const match of source.matchAll(/add_api_method\(\s*["']([A-Za-z0-9_]+)["']\s*,\s*\[([^\]]*)\]/g)) {
    const method = match[1];
    const verbList = match[2];
    if (method === undefined || verbList === undefined) {
      continue;
    }
    const verbs = [...verbList.matchAll(/["']([A-Za-z]+)["']/g)].map((verb) => verb[1] ?? "");
    verbsByMethod.set(method, verbs);
  }

  const lines = source.split("\n");
  const functionStarts: { index: number; visibility: string; method: string }[] = [];
  lines.forEach((text, index) => {
    const match = functionPattern.exec(text);
    if (match !== null) {
      functionStarts.push({ index, visibility: match[1]?.trim() ?? "public", method: match[3] ?? "" });
    }
  });

  const methods: RoutableMethod[] = [];
  functionStarts.forEach((start, position) => {
    if (start.visibility !== "public" || start.method.startsWith("_")) {
      return;
    }
    const end = functionStarts[position + 1]?.index ?? lines.length;
    const body = lines.slice(start.index, end).join("\n");
    const pages = new Set<string>();
    for (const assignment of body.matchAll(/\$data->page\s*=\s*([^;]+);/g)) {
      for (const page of (assignment[1] ?? "").matchAll(/['"]([^'"]+)['"]/g)) {
        pages.add(page[1] ?? "");
      }
    }
    methods.push({
      controller,
      method: start.method,
      line: start.index + 1,
      applicationProgrammingInterfaceVerbs: verbsByMethod.get(start.method) ?? [],
      pages: [...pages].sort(),
    });
  });
  return methods;
}

const codeClass = 0;
const stringClass = 1;
const commentClass = 2;

interface ClassifiedSource {
  readonly classes: Uint8Array;
  readonly depths: Int32Array;
  readonly stringStarts: Uint8Array;
}

function classifySource(source: string): ClassifiedSource {
  const classes = new Uint8Array(source.length);
  const depths = new Int32Array(source.length);
  const stringStarts = new Uint8Array(source.length);
  let depth = 0;
  let index = 0;
  const mark = (kind: number, stop: number): void => {
    classes.fill(kind, index, stop);
    depths.fill(depth, index, stop);
    index = stop;
  };
  while (index < source.length) {
    const character = source[index];
    const next = source[index + 1];
    if (character === "/" && next === "*") {
      const end = source.indexOf("*/", index + 2);
      mark(commentClass, end === -1 ? source.length : end + 2);
    } else if ((character === "/" && next === "/") || character === "#") {
      const end = source.indexOf("\n", index);
      mark(commentClass, end === -1 ? source.length : end);
    } else if (character === "'" || character === '"') {
      let end = index + 1;
      while (end < source.length && source[end] !== character) {
        end += source[end] === "\\" ? 2 : 1;
      }
      stringStarts[index] = 1;
      mark(stringClass, Math.min(end + 1, source.length));
    } else {
      if (character === "]" || character === ")") {
        depth -= 1;
      }
      classes[index] = codeClass;
      depths[index] = depth;
      if (character === "[" || character === "(") {
        depth += 1;
      }
      index += 1;
    }
  }
  return { classes, depths, stringStarts };
}

function lineStarts(source: string): number[] {
  const starts = [0];
  for (let index = 0; index < source.length; index += 1) {
    if (source[index] === "\n") {
      starts.push(index + 1);
    }
  }
  return starts;
}

function lineIndexOf(starts: readonly number[], position: number): number {
  let low = 0;
  let high = starts.length - 1;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if ((starts[middle] ?? 0) <= position) {
      low = middle;
    } else {
      high = middle - 1;
    }
  }
  return low;
}

function enclosingFunctionsByLine(source: string, outerFunction: string): string[] {
  let current = outerFunction;
  return source.split("\n").map((text) => {
    const match = functionPattern.exec(text);
    if (match !== null) {
      current = match[3] ?? current;
    }
    return current;
  });
}

interface RecordSpan {
  readonly start: number;
  readonly end: number;
  readonly depth: number;
}

function findRecordSpan(source: string, classified: ClassifiedSource, position: number): RecordSpan {
  const depth = classified.depths[position] ?? 0;
  if (depth > 0) {
    const isOutside = (index: number): boolean =>
      classified.classes[index] === codeClass && (classified.depths[index] ?? 0) < depth;
    let start = position;
    while (start > 0 && !isOutside(start - 1)) {
      start -= 1;
    }
    let end = position;
    while (end < source.length && !isOutside(end)) {
      end += 1;
    }
    return { start, end, depth };
  }
  const lineEnd = source.indexOf("\n", position);
  return { start: source.lastIndexOf("\n", position) + 1, end: lineEnd === -1 ? source.length : lineEnd, depth: 0 };
}

export interface DeclaredValue {
  readonly text: string;
  readonly literal: boolean;
}

function interpretValue(raw: string): DeclaredValue {
  const value = raw.replace(/\s+/g, " ").trim();
  const singleQuoted = /^'((?:[^'\\]|\\.)*)'$/.exec(value);
  if (singleQuoted !== null) {
    return { text: (singleQuoted[1] ?? "").replace(/\\(['\\])/g, "$1"), literal: true };
  }
  const doubleQuoted = /^"((?:[^"\\]|\\.)*)"$/.exec(value);
  if (doubleQuoted !== null) {
    return { text: (doubleQuoted[1] ?? "").replace(/\\(["\\])/g, "$1"), literal: true };
  }
  if (/^(true|false|null)$/i.test(value)) {
    return { text: value.toUpperCase(), literal: true };
  }
  return { text: value, literal: /^-?\d+(\.\d+)?$/.test(value) };
}

const keyPattern = /'([A-Za-z_]+)'\s*=>/g;

function readRecordKeys(source: string, classified: ClassifiedSource, span: RecordSpan): Map<string, DeclaredValue> {
  const values = new Map<string, DeclaredValue>();
  for (const match of source.slice(span.start, span.end).matchAll(keyPattern)) {
    const position = span.start + match.index;
    const key = match[1] ?? "";
    if (classified.stringStarts[position] !== 1 || classified.depths[position] !== span.depth || values.has(key)) {
      continue;
    }
    let raw = "";
    for (let cursor = position + match[0].length; cursor < span.end; cursor += 1) {
      const isCode = classified.classes[cursor] === codeClass;
      if (isCode && classified.depths[cursor] === span.depth && source[cursor] === ",") {
        break;
      }
      if (classified.classes[cursor] !== commentClass) {
        raw += source[cursor] ?? "";
      }
    }
    values.set(key, interpretValue(raw));
  }
  return values;
}

function plainText(value: string): string {
  return value
    .replace(/<[^>]*>/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function fieldKindOf(sourceFile: string): FieldKind {
  const normalized = sourceFile.replaceAll("\\", "/");
  if (normalized.endsWith("libraries/config/Search.php")) {
    return "search filter";
  }
  if (normalized.endsWith("libraries/config/fields/Search_fields.php")) {
    return "list column";
  }
  return "form field";
}

interface DefinitionPlace {
  readonly sourceFile: string;
  readonly enclosingFunction: string;
  readonly line: number;
  readonly commentedOut: boolean;
}

function buildDefinition(place: DefinitionPlace, values: ReadonlyMap<string, DeclaredValue>, unreadable: string): FieldDefinition {
  const text = (key: string): string => values.get(key)?.text ?? "";
  const field = values.get("field");
  return {
    ...place,
    kind: fieldKindOf(place.sourceFile),
    field: field === undefined ? unreadable : field.literal ? field.text : "(computed)",
    displayName: plainText(text("name")),
    inputType: text("input_type"),
    required: text("required"),
    adminOnly: text("admin_only"),
    editable: text("editable"),
    columnOffered: text("display"),
    columnDefault: text("default"),
    exportQuery: text("export"),
    query: text("query"),
    description: plainText(text("desc")).slice(0, 300),
    declaredKeys: [...values.keys()],
  };
}

function stripCommentMarkers(comment: string): string {
  if (comment.startsWith("/*")) {
    return comment.slice(2, comment.endsWith("*/") && comment.length >= 4 ? -2 : undefined);
  }
  if (comment.startsWith("//")) {
    return comment.slice(2);
  }
  if (comment.startsWith("#")) {
    return comment.slice(1);
  }
  return comment;
}

export interface RawRecord {
  readonly enclosingFunction: string;
  readonly line: number;
  readonly commentedOut: boolean;
  readonly values: ReadonlyMap<string, DeclaredValue>;
  readonly unreadable: string;
}

function anchorPattern(key: string): RegExp {
  return new RegExp(`'${key}'\\s*=>\\s*`, "g");
}

function readRecords(
  source: string,
  anchorKey: string,
  firstLine: number,
  outerFunction: string,
  commentedOut: boolean,
): RawRecord[] {
  const classified = classifySource(source);
  const starts = lineStarts(source);
  const functions = enclosingFunctionsByLine(source, outerFunction);
  const records: RawRecord[] = [];
  let handledUntil = -1;
  for (const match of source.matchAll(anchorPattern(anchorKey))) {
    const position = match.index;
    if (position < handledUntil) {
      continue;
    }
    const lineIndex = lineIndexOf(starts, position);
    const enclosingFunction = functions[lineIndex] ?? outerFunction;
    const place = { enclosingFunction, line: firstLine + lineIndex, commentedOut };
    if (classified.classes[position] === commentClass) {
      let start = position;
      while (start > 0 && classified.classes[start - 1] === commentClass) {
        start -= 1;
      }
      let end = position;
      while (end < source.length && classified.classes[end] === commentClass) {
        end += 1;
      }
      const comment = source.slice(start, end);
      const inner = stripCommentMarkers(comment);
      const commentLine = firstLine + lineIndexOf(starts, start);
      if (inner === comment) {
        for (const unreadableMatch of comment.matchAll(anchorPattern(anchorKey))) {
          const unreadableLine = commentLine + comment.slice(0, unreadableMatch.index).split("\n").length - 1;
          records.push({ ...place, line: unreadableLine, commentedOut: true, values: new Map(), unreadable: "(unreadable comment)" });
        }
      } else {
        records.push(...readRecords(inner, anchorKey, commentLine, enclosingFunction, true));
      }
      handledUntil = end;
      continue;
    }
    if (classified.stringStarts[position] !== 1) {
      records.push({ ...place, values: new Map(), unreadable: "(inside a string)" });
      continue;
    }
    const span = findRecordSpan(source, classified, position);
    records.push({ ...place, values: readRecordKeys(source, classified, span), unreadable: "" });
  }
  return records;
}

export function listRecords(source: string, anchorKey: string): RawRecord[] {
  return readRecords(source, anchorKey, 1, "(file level)", false);
}

export function listFieldDefinitions(sourceFile: string, source: string): FieldDefinition[] {
  return listRecords(source, "field").map((record) =>
    buildDefinition(
      { sourceFile, enclosingFunction: record.enclosingFunction, line: record.line, commentedOut: record.commentedOut },
      record.values,
      record.unreadable === "" ? "(computed)" : record.unreadable,
    ),
  );
}

export function countKeys(source: string, key: string): number {
  return [...source.matchAll(anchorPattern(key))].length;
}

export function findRecordCountMismatches(source: string, records: readonly { readonly commentedOut: boolean }[], anchorKey: string): string[] {
  const mismatches: string[] = [];
  const expectedAll = countKeys(source, anchorKey);
  if (records.length !== expectedAll) {
    mismatches.push(`'${anchorKey}' records: counted ${String(expectedAll)}, parsed ${String(records.length)}`);
  }
  const expectedLive = countKeys(removeCommentsIndependently(source), anchorKey);
  const live = records.filter((record) => !record.commentedOut).length;
  if (live !== expectedLive) {
    mismatches.push(`live '${anchorKey}' records: counted ${String(expectedLive)}, parsed ${String(live)}`);
  }
  return mismatches;
}

export function countFieldKeys(source: string): number {
  return [...source.matchAll(fieldKeyPattern)].length;
}

const stringOrCommentPattern = /'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|\/\*[\s\S]*?(?:\*\/|$)|\/\/[^\n]*|#[^\n]*/g;

export function removeCommentsIndependently(source: string): string {
  return source.replace(stringOrCommentPattern, (token) => (token.startsWith("'") || token.startsWith('"') ? token : ""));
}

export const independentlyCountedKeys = ["default", "display", "export"] as const;

export function findCountMismatches(source: string, definitions: readonly FieldDefinition[]): string[] {
  const mismatches: string[] = [];
  const expectedAll = countFieldKeys(source);
  if (definitions.length !== expectedAll) {
    mismatches.push(`field definitions: counted ${String(expectedAll)}, parsed ${String(definitions.length)}`);
  }
  const live = definitions.filter((definition) => !definition.commentedOut);
  const liveSource = removeCommentsIndependently(source);
  const expectedLive = countFieldKeys(liveSource);
  if (live.length !== expectedLive) {
    mismatches.push(`live field definitions: counted ${String(expectedLive)}, parsed ${String(live.length)}`);
  }
  for (const key of independentlyCountedKeys) {
    const expected = [...liveSource.matchAll(new RegExp(`'${key}'\\s*=>`, "g"))].length;
    const parsed = live.filter((definition) => definition.declaredKeys.includes(key)).length;
    if (parsed !== expected) {
      mismatches.push(`'${key}' on live definitions: counted ${String(expected)}, parsed ${String(parsed)}`);
    }
  }
  return mismatches;
}

export type RouteKind = "setting" | "exact" | "pattern";

export interface Route {
  readonly from: string;
  readonly to: string;
  readonly line: number;
  readonly kind: RouteKind;
}

const routeSettings = new Set(["default_controller", "404_override", "translate_uri_dashes"]);
const routeAssignmentPattern = /\$route\[\s*(['"])(.*?)\1\s*\]\s*=\s*(?:(['"])(.*?)\3|([A-Za-z_]+))\s*;/g;

function blankCommentsKeepingLines(source: string): string {
  return source.replace(stringOrCommentPattern, (token) => (token.startsWith("'") || token.startsWith('"') ? token : token.replace(/[^\n]/g, "")));
}

export function readRoutes(source: string): Route[] {
  const live = blankCommentsKeepingLines(source);
  return [...live.matchAll(routeAssignmentPattern)].map((match) => {
    const from = match[2] ?? "";
    const kind: RouteKind = routeSettings.has(from) ? "setting" : /[(:]/.test(from) ? "pattern" : "exact";
    return {
      from,
      to: match[4] ?? match[5] ?? "",
      line: live.slice(0, match.index).split("\n").length,
      kind,
    };
  });
}

export function countRoutesIndependently(source: string): number {
  return [...removeCommentsIndependently(source).matchAll(/\$route\s*\[/g)].length;
}

export function resolveRoute(uri: string, routes: readonly Route[]): string | undefined {
  const target = uri.toLowerCase();
  const exact = routes.find((route) => route.kind === "exact" && route.from.toLowerCase() === target);
  if (exact !== undefined) {
    return exact.to.toLowerCase();
  }
  for (const route of routes) {
    if (route.kind !== "pattern") {
      continue;
    }
    const expression = new RegExp(`^${route.from.replaceAll(":any", "[^/]+").replaceAll(":num", "[0-9]+")}$`, "i");
    if (expression.test(target)) {
      return target.replace(expression, route.to).toLowerCase();
    }
  }
  return undefined;
}

export function controllerMethodOfRoute(resolved: string): string {
  const [controller = "", method = "index"] = resolved.split("/");
  return `${controller}/${method}`;
}
