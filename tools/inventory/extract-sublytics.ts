import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import {
  countFieldKeys,
  listFieldDefinitions,
  listRoutableMethods,
  type FieldDefinition,
  type RoutableMethod,
} from "./parse-sublytics.ts";

const outputDirectory = path.join("docs", "inventory", "generated");

function csvCell(value: string | number): string {
  const text = String(value);
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function csv(header: readonly string[], rows: readonly (readonly (string | number)[])[]): string {
  return [header, ...rows].map((row) => row.map(csvCell).join(",")).join("\n") + "\n";
}

async function listPhpFiles(directory: string): Promise<string[]> {
  const entries = await readdir(directory, { withFileTypes: true, recursive: true });
  return entries
    .filter((entry) => entry.isFile() && entry.name.endsWith(".php"))
    .map((entry) => path.join(entry.parentPath, entry.name))
    .sort();
}

async function main(): Promise<void> {
  const sublyticsRoot = process.argv[2];
  const sublyticsCommit = process.argv[3] ?? "(not given)";
  if (sublyticsRoot === undefined) {
    throw new Error("Usage: node tools/inventory/extract-sublytics.ts <path to sublytics> [commit]");
  }
  const applicationDirectory = path.join(sublyticsRoot, "application");
  const controllerFiles = await listPhpFiles(path.join(applicationDirectory, "controllers"));
  const fieldSourceFiles = [
    ...controllerFiles,
    ...(await listPhpFiles(path.join(applicationDirectory, "libraries"))),
  ];

  const methods: RoutableMethod[] = [];
  for (const file of controllerFiles) {
    const controller = path.relative(path.join(applicationDirectory, "controllers"), file).replace(/\.php$/, "");
    methods.push(...listRoutableMethods(controller, await readFile(file, "utf8")));
  }

  const fields: FieldDefinition[] = [];
  const mismatches: string[] = [];
  let expectedFieldCount = 0;
  for (const file of fieldSourceFiles) {
    const source = await readFile(file, "utf8");
    const relative = path.relative(sublyticsRoot, file);
    const found = listFieldDefinitions(relative, source);
    const expected = countFieldKeys(source);
    expectedFieldCount += expected;
    if (found.length !== expected) {
      mismatches.push(`${relative}: expected ${String(expected)} field definitions, parsed ${String(found.length)}`);
    }
    fields.push(...found);
  }

  if (controllerFiles.length === 0 || fields.length === 0 || mismatches.length > 0) {
    process.stderr.write(
      `Refusing to write: controllers ${String(controllerFiles.length)}, fields ${String(fields.length)}\n${mismatches.join("\n")}\n`,
    );
    process.exitCode = 1;
    return;
  }

  await mkdir(outputDirectory, { recursive: true });
  await writeFile(
    path.join(outputDirectory, "controller-methods.csv"),
    csv(
      ["controller", "method", "address", "line", "kind", "api_verbs", "pages"],
      methods.map((entry) => [
        entry.controller,
        entry.method,
        `/${entry.controller.toLowerCase()}/${entry.method}`,
        entry.line,
        entry.pages.length > 0 ? "screen" : "action",
        entry.applicationProgrammingInterfaceVerbs.join(" "),
        entry.pages.join(" "),
      ]),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "fields.csv"),
    csv(
      ["source_file", "function", "line", "field", "name", "input_type", "required", "admin_only", "editable", "description"],
      fields.map((entry) => [
        entry.sourceFile,
        entry.enclosingFunction,
        entry.line,
        entry.field,
        entry.displayName,
        entry.inputType,
        entry.required,
        entry.adminOnly,
        entry.editable,
        entry.description,
      ]),
    ),
  );
  const summary = {
    extractedAt: new Date().toISOString(),
    sublyticsCommit,
    controllers: controllerFiles.length,
    routableMethods: methods.length,
    screenMethods: methods.filter((entry) => entry.pages.length > 0).length,
    distinctPages: new Set(methods.flatMap((entry) => entry.pages)).size,
    methodsAlsoServedAsApi: methods.filter((entry) => entry.applicationProgrammingInterfaceVerbs.length > 0).length,
    fieldDefinitions: fields.length,
    fieldDefinitionsCountedIndependently: expectedFieldCount,
    distinctFieldNames: new Set(fields.map((entry) => entry.field)).size,
    adminOnlyFieldDefinitions: fields.filter((entry) => entry.adminOnly.toUpperCase() === "TRUE").length,
  };
  await writeFile(path.join(outputDirectory, "summary.json"), JSON.stringify(summary, null, 2) + "\n");
  process.stdout.write(JSON.stringify(summary, null, 2) + "\n");
}

await main();
