export interface RoutableMethod {
  readonly controller: string;
  readonly method: string;
  readonly line: number;
  readonly applicationProgrammingInterfaceVerbs: readonly string[];
  readonly pages: readonly string[];
}

export interface FieldDefinition {
  readonly sourceFile: string;
  readonly enclosingFunction: string;
  readonly field: string;
  readonly displayName: string;
  readonly inputType: string;
  readonly required: string;
  readonly adminOnly: string;
  readonly editable: string;
  readonly description: string;
  readonly line: number;
}

const functionPattern =
  /^\s*(public\s+|private\s+|protected\s+)?(static\s+)?function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/;
const fieldKeyPattern = /'field'\s*=>\s*/g;
const fieldValuePattern = /'field'\s*=>\s*(?:'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)")?/;
const recordScanLimit = 60;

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

function readKey(lines: readonly string[], key: string): string {
  const pattern = new RegExp(
    `'${key}'\\s*=>\\s*(?:'((?:[^'\\\\]|\\\\.)*)'|"((?:[^"\\\\]|\\\\.)*)"|([A-Za-z_]+)\\s*[,\\]])`,
  );
  for (const text of lines) {
    const match = pattern.exec(text);
    if (match !== null) {
      return match[1] ?? match[2] ?? match[3] ?? "";
    }
  }
  return "(computed or absent)";
}

function plainText(value: string): string {
  return value
    .replace(/<[^>]*>/g, "")
    .replace(/\\'/g, "'")
    .replace(/\s+/g, " ")
    .trim();
}

export function countFieldKeys(source: string): number {
  return [...source.matchAll(fieldKeyPattern)].length;
}

export function listFieldDefinitions(sourceFile: string, source: string): FieldDefinition[] {
  const lines = source.split("\n");
  const definitions: FieldDefinition[] = [];
  let enclosingFunction = "(file level)";

  lines.forEach((text, index) => {
    const functionMatch = functionPattern.exec(text);
    if (functionMatch !== null) {
      enclosingFunction = functionMatch[3] ?? enclosingFunction;
    }
    const keyMatches = [...text.matchAll(fieldKeyPattern)].length;
    if (keyMatches === 0) {
      return;
    }
    const valueMatch = fieldValuePattern.exec(text);
    const field = valueMatch?.[1] ?? valueMatch?.[2] ?? "(computed)";

    const following: string[] = [];
    for (let offset = 0; offset < recordScanLimit; offset += 1) {
      const next = lines[index + offset];
      if (next === undefined) {
        break;
      }
      if (offset > 0 && (fieldKeyPattern.test(next) || functionPattern.test(next))) {
        fieldKeyPattern.lastIndex = 0;
        break;
      }
      fieldKeyPattern.lastIndex = 0;
      following.push(next);
    }

    for (let repeat = 0; repeat < keyMatches; repeat += 1) {
      definitions.push({
        sourceFile,
        enclosingFunction,
        field,
        displayName: plainText(readKey(following, "name")),
        inputType: readKey(following, "input_type"),
        required: readKey(following, "required"),
        adminOnly: readKey(following, "admin_only"),
        editable: readKey(following, "editable"),
        description: plainText(readKey(following, "desc")).slice(0, 300),
        line: index + 1,
      });
    }
  });
  return definitions;
}
