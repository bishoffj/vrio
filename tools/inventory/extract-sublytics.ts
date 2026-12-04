import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import {
  countFieldKeys,
  findCountMismatches,
  listFieldDefinitions,
  listRoutableMethods,
  readRoutes,
  countRoutesIndependently,
  resolveRoute,
  controllerMethodOfRoute,
  type FieldDefinition,
  type RoutableMethod,
} from "./parse-sublytics.ts";
import {
  applyDimensionChanges,
  findMissingDimensions,
  readDimensionChanges,
  readDimensionDefinitions,
  readReportFile,
  type DimensionChange,
  type DimensionDefinition,
  type ReportDefinition,
  type ReportMetric,
} from "./parse-reports.ts";
import {
  countAllowlistEntriesIndependently,
  countSpecOperationsIndependently,
  readLegacyAllowlist,
  readSpecOperations,
} from "./parse-api.ts";
import {
  countProducerCalls,
  readEventReferences,
  readEventTypes,
  readResponderSlotAliases,
  readResponderSlotUses,
  type EventReference,
} from "./parse-events.ts";
import { countSubdomainCallsIndependently, environmentNames, readTenantGates, tenantNameOf, type TenantGate } from "./parse-tenants.ts";
import {
  applyMoneyChanges,
  countMoneyTypeWords,
  moneyColumnRole,
  readDumpMoneyColumns,
  readMigrationMoneyChanges,
  readMovementTypes,
  readMovementTypeUses,
  type MoneyColumnChange,
  type MovementTypeUse,
} from "./parse-money.ts";
import { countJobsIndependently, indexFunctionOutputs, readJobs, traceCalls, type FunctionOutputs, type Job } from "./parse-batch.ts";
import {
  countPlaceholderLiteralsIndependently,
  countPostbackCallersIndependently,
  placeholderGroup,
  readDataKeyAssignments,
  readLookupValues,
  readPlaceholderLiterals,
  readPostbackCalls,
  readTemplatePlaceholders,
} from "./parse-notices.ts";
import {
  countApiEventsIndependently,
  countForwardAssignmentsIndependently,
  isMoneyLikeField,
  readForwardAssignments,
  readSchemaFields,
  readTemplateRoutes,
  requiredLibraries,
  sublyticsEndpointOf,
  type ApiRoute,
  type ForwardAssignment,
  type SchemaField,
} from "./parse-vrio-api.ts";
import { access } from "node:fs/promises";
import { countExportCalls, listExportCalls, readDerivedFieldSets, type ExportCall } from "./parse-exports.ts";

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
  const exportCalls: ExportCall[] = [];
  const exportMismatches: string[] = [];
  for (const file of controllerFiles) {
    const controller = path.relative(path.join(applicationDirectory, "controllers"), file).replace(/\.php$/, "");
    const source = await readFile(file, "utf8");
    methods.push(...listRoutableMethods(controller, source));
    const calls = listExportCalls(controller, source);
    const expectedCalls = countExportCalls(source);
    if (calls.length !== expectedCalls) {
      exportMismatches.push(`controllers/${controller}.php: export calls counted ${String(expectedCalls)}, parsed ${String(calls.length)}`);
    }
    exportCalls.push(...calls);
  }

  const fields: FieldDefinition[] = [];
  const mismatches: string[] = [...exportMismatches];
  const routesSource = await readFile(path.join(applicationDirectory, "config", "routes.php"), "utf8");
  const routes = readRoutes(routesSource);
  const expectedRouteCount = countRoutesIndependently(routesSource);
  if (routes.length !== expectedRouteCount) {
    mismatches.push(`config/routes.php: routes counted ${String(expectedRouteCount)}, parsed ${String(routes.length)}`);
  }
  const routedKeyOf = (key: string): string | undefined => {
    const resolved = resolveRoute(key, routes);
    return resolved === undefined ? undefined : controllerMethodOfRoute(resolved);
  };
  let expectedFieldCount = 0;
  for (const file of fieldSourceFiles) {
    const source = await readFile(file, "utf8");
    const relative = path.relative(sublyticsRoot, file);
    const found = listFieldDefinitions(relative, source);
    expectedFieldCount += countFieldKeys(source);
    mismatches.push(...findCountMismatches(source, found).map((mismatch) => `${relative}: ${mismatch}`));
    fields.push(...found);
  }

  const reportDirectory = path.join(applicationDirectory, "libraries", "report");
  const reportFiles = (await listPhpFiles(reportDirectory)).filter((file) => /\/Report_(?!init\.php$|filters\.php$)[^/]+\.php$/.test(file));
  const reports: ReportDefinition[] = [];
  const metrics: ReportMetric[] = [];
  for (const file of reportFiles) {
    const relative = path.relative(sublyticsRoot, file);
    const parsed = readReportFile(relative, await readFile(file, "utf8"));
    mismatches.push(...parsed.mismatches.map((mismatch) => `${relative}: ${mismatch}`));
    if (parsed.report !== undefined) {
      reports.push(parsed.report);
    }
    metrics.push(...parsed.metrics);
  }
  const migrationFiles = await listPhpFiles(path.join(applicationDirectory, "migrations"));
  const migrationSources = new Map<string, string>();
  const dimensionDefinitions: DimensionDefinition[] = [];
  const dimensionChanges: DimensionChange[] = [];
  let dimensionChangeCalls = 0;
  let unresolvedDimensionChangeCalls = 0;
  for (const file of migrationFiles) {
    const relative = path.relative(sublyticsRoot, file);
    const source = await readFile(file, "utf8");
    migrationSources.set(relative, source);
    const parsed = readDimensionDefinitions(relative, source);
    mismatches.push(...parsed.mismatches.map((mismatch) => `${relative}: ${mismatch}`));
    dimensionDefinitions.push(...parsed.definitions);
    const changed = readDimensionChanges(relative, source);
    dimensionChanges.push(...changed.changes);
    dimensionChangeCalls += changed.calls;
    unresolvedDimensionChangeCalls += changed.unresolvedCalls;
  }
  const finalDimensions = new Map(
    reports.map((report) => [report.identifier, applyDimensionChanges(report.dimensions, report.identifier, dimensionChanges)]),
  );
  const finalReports = reports.map((report) => ({ ...report, dimensions: finalDimensions.get(report.identifier) ?? report.dimensions }));
  const catalog = new Map<string, { first: DimensionDefinition; last: DimensionDefinition; definitions: number }>();
  for (const definition of dimensionDefinitions.filter((entry) => !entry.commentedOut)) {
    const known = catalog.get(definition.url);
    catalog.set(definition.url, {
      first: known?.first ?? definition,
      last: definition,
      definitions: (known?.definitions ?? 0) + 1,
    });
  }
  const changingMigrations = (identifier: string, table: string): number => {
    const quoted = [`'${identifier}'`, `"${identifier}"`];
    const changesTable = new RegExp(`(update|delete)\\(\\s*['"]${table}['"]`);
    let count = 0;
    for (const source of migrationSources.values()) {
      if (quoted.some((literal) => source.includes(literal)) && changesTable.test(source)) {
        count += 1;
      }
    }
    return count;
  };
  const missingDimensions = findMissingDimensions(finalReports, new Set(catalog.keys()));
  if (reports.length === 0 || catalog.size === 0) {
    mismatches.push(`reports ${String(reports.length)}, dimensions in catalog ${String(catalog.size)}`);
  }

  const eventTypes = readEventTypes(await readFile(path.join(applicationDirectory, "models", "Push_event_m.php"), "utf8"));
  const eventReferences: EventReference[] = [];
  const responderSlotUses = new Map<string, number>();
  const responderSlotAliases = new Map<string, string>();
  const eventSourceFiles = [
    ...fieldSourceFiles,
    ...(await listPhpFiles(path.join(applicationDirectory, "models"))),
    ...(await listPhpFiles(path.join(applicationDirectory, "core"))),
  ];
  for (const file of [...new Set(eventSourceFiles)]) {
    const relative = path.relative(sublyticsRoot, file);
    const source = await readFile(file, "utf8");
    const parsed = readEventReferences(relative, source, relative.includes("/libraries/connection/"));
    const expectedProducers = countProducerCalls(source);
    if (parsed.producerCalls !== expectedProducers) {
      mismatches.push(`${relative}: event producer calls counted ${String(expectedProducers)}, parsed ${String(parsed.producerCalls)}`);
    }
    eventReferences.push(...parsed.references);
    if (!relative.endsWith("libraries/config/Fields.php") && !relative.includes("libraries/config/fields/") && !relative.endsWith("libraries/config/Search.php")) {
      for (const [alias, original] of readResponderSlotAliases(source)) {
        responderSlotAliases.set(alias, original);
      }
      for (const [slot, count] of readResponderSlotUses(source)) {
        responderSlotUses.set(slot, (responderSlotUses.get(slot) ?? 0) + count);
      }
    }
  }
  const unknownEventNames = [...new Set(eventReferences.map((reference) => reference.eventName))].filter(
    (name) => !eventTypes.some((type) => type.name === name),
  );
  if (eventTypes.length === 0 || unknownEventNames.length > 0) {
    mismatches.push(`event types ${String(eventTypes.length)}; referenced but not defined: ${unknownEventNames.join(" ")}`);
  }

  const tenantGates: TenantGate[] = [];
  for (const file of await listPhpFiles(applicationDirectory)) {
    const relative = path.relative(sublyticsRoot, file);
    if (relative.includes("/migrations/")) {
      continue;
    }
    const source = await readFile(file, "utf8");
    const gates = readTenantGates(relative, source);
    const parsedCalls = gates.filter((gate) => gate.gate === "check_subdomain").length;
    const expectedCalls = countSubdomainCallsIndependently(source);
    if (parsedCalls !== expectedCalls) {
      mismatches.push(`${relative}: check_subdomain calls counted ${String(expectedCalls)}, parsed ${String(parsedCalls)}`);
    }
    tenantGates.push(...gates);
  }

  const schemaDump = await readFile(path.join(sublyticsRoot, "mysql", "vrio_latest.sql"), "utf8");
  const baseMoneyColumns = readDumpMoneyColumns(schemaDump);
  const moneyChanges: MoneyColumnChange[] = [];
  for (const [relative, source] of migrationSources) {
    const parsed = readMigrationMoneyChanges(relative, source);
    const expected = countMoneyTypeWords(source);
    if (parsed.definitions + parsed.casts + parsed.displayTypes !== expected) {
      mismatches.push(`${relative}: money type words counted ${String(expected)}, parsed ${String(parsed.definitions + parsed.casts + parsed.displayTypes)}`);
    }
    moneyChanges.push(...parsed.changes);
  }
  const moneyColumns = applyMoneyChanges(baseMoneyColumns, moneyChanges);
  if (moneyChanges.some((change) => change.table === "(unknown)")) {
    mismatches.push(`money columns with no table: ${moneyChanges.filter((change) => change.table === "(unknown)").map((change) => `${change.sourceFile}:${change.column}`).join(" ")}`);
  }
  const movementTypes = readMovementTypes(schemaDump, [...migrationSources.values()]);
  const movementUses: MovementTypeUse[] = [];
  for (const file of [...new Set(eventSourceFiles)]) {
    movementUses.push(...readMovementTypeUses(path.relative(sublyticsRoot, file), await readFile(file, "utf8")));
  }

  const jobControllers = ["Batch", "Batch_php8", "Fpbatch", "Webhookbatch", "Appprocess", "Trigger"];
  const jobs: Job[] = [];
  for (const controller of jobControllers) {
    const source = await readFile(path.join(applicationDirectory, "controllers", `${controller}.php`), "utf8");
    const parsed = readJobs(controller, source);
    const expected = countJobsIndependently(source);
    if (parsed.length !== expected) {
      mismatches.push(`controllers/${controller}.php: job methods counted ${String(expected)}, parsed ${String(parsed.length)}`);
    }
    jobs.push(...parsed);
  }
  const functionIndex = new Map<string, FunctionOutputs>();
  const fileOfObject = new Map<string, string>();
  for (const file of [...new Set(eventSourceFiles)]) {
    const relative = path.relative(sublyticsRoot, file);
    for (const [key, outputs] of indexFunctionOutputs(relative, await readFile(file, "utf8"))) {
      functionIndex.set(key, outputs);
    }
    const base = path.basename(file, ".php").toLowerCase();
    if (!relative.includes("/controllers/")) {
      fileOfObject.set(base.replace(/^my_/, ""), relative);
      if (!fileOfObject.has(base)) {
        fileOfObject.set(base, relative);
      }
    }
  }
  const traceDepth = 3;
  const frameworkObjects = new Set(["load", "uri", "db", "input", "output", "session", "config", "lang", "benchmark", "router", "security", "upload", "zip", "encryption", "agent", "dbforge", "parser", "pagination", "table", "user_agent", "email"]);

  const placeholderFiles = new Map<string, Map<string, number>>();
  const codeSources = new Map<string, string>();
  for (const file of [...new Set(eventSourceFiles)]) {
    const relative = path.relative(sublyticsRoot, file);
    if (relative.includes("/libraries/config/")) {
      continue;
    }
    const source = await readFile(file, "utf8");
    codeSources.set(relative, source);
    const found = readPlaceholderLiterals(source);
    const expected = countPlaceholderLiteralsIndependently(source);
    const parsed = [...found.values()].reduce((total, count) => total + count, 0);
    if (parsed !== expected) {
      mismatches.push(`${relative}: placeholder literals counted ${String(expected)}, parsed ${String(parsed)}`);
    }
    for (const [name, count] of found) {
      const perFile = placeholderFiles.get(name) ?? new Map<string, number>();
      perFile.set(relative, count);
      placeholderFiles.set(name, perFile);
    }
  }
  const stockDirectory = path.join(applicationDirectory, "views", "responder", "stock");
  const stockTemplates = new Map<string, Set<string>>();
  for (const file of await listPhpFiles(stockDirectory)) {
    stockTemplates.set(path.basename(file, ".php"), readTemplatePlaceholders(await readFile(file, "utf8")));
  }
  const templateOnly = new Set([...stockTemplates.values()].flatMap((names) => [...names]).filter((name) => !placeholderFiles.has(name) && !/^tracking\d+$/.test(name)));
  const viaDataKeys = new Map<string, string[]>();
  for (const [relative, source] of codeSources) {
    for (const name of readDataKeyAssignments(source, templateOnly)) {
      viaDataKeys.set(name, [...(viaDataKeys.get(name) ?? []), relative]);
    }
  }
  const unreplacedInStockTemplates = [...templateOnly].filter((name) => !viaDataKeys.has(name)).sort();
  const billingRelative = "application/libraries/connection/Sublyticsbilling.php";
  const billingSource = codeSources.get(billingRelative) ?? "";
  const postbackCalls = readPostbackCalls(billingSource);
  const expectedPostbackCallers = countPostbackCallersIndependently(billingSource);
  if (postbackCalls.length !== expectedPostbackCallers || postbackCalls.length === 0) {
    mismatches.push(`${billingRelative}: postback senders counted ${String(expectedPostbackCallers)}, parsed ${String(postbackCalls.length)}`);
  }
  const editorPlaceholders = readPlaceholderLiterals(codeSources.get("application/controllers/Responder.php") ?? "");

  const apiControllerSource = await readFile(path.join(applicationDirectory, "controllers", "Api.php"), "utf8");
  const allowlist = readLegacyAllowlist(apiControllerSource, await readFile(path.join(applicationDirectory, "config", "constants.php"), "utf8"));
  const expectedAllowlist = countAllowlistEntriesIndependently(apiControllerSource);
  if (allowlist.endpoints.size !== expectedAllowlist) {
    mismatches.push(`controllers/Api.php: legacy allowlist entries counted ${String(expectedAllowlist)}, parsed ${String(allowlist.endpoints.size)}`);
  }
  const specText = await readFile(path.join(sublyticsRoot, "assets", "swagger.json"), "utf8");
  const specOperations = readSpecOperations(specText, allowlist.aliases);
  const expectedSpecOperations = countSpecOperationsIndependently(specText);
  if (specOperations.length !== expectedSpecOperations) {
    mismatches.push(`assets/swagger.json: operations counted ${String(expectedSpecOperations)}, parsed ${String(specOperations.length)}`);
  }

  const vrioApiRoot = process.env.VRIO_API_ROOT ?? path.join("..", "vrio-api");
  const vrioApiPresent = await access(path.join(vrioApiRoot, "template.yaml")).then(() => true, () => false);
  let vrioApiCommit = "(not found)";
  let apiRoutes: ApiRoute[] = [];
  const forwardsByHandler = new Map<string, ForwardAssignment[]>();
  const vrioApiStores = new Map<string, string[]>();
  const apiSchemas = new Map<string, SchemaField[]>();
  if (vrioApiPresent) {
    const head = (await readFile(path.join(vrioApiRoot, ".git", "HEAD"), "utf8").catch(() => "")).trim();
    const reference = /^ref:\s*(\S+)$/.exec(head)?.[1];
    vrioApiCommit = reference === undefined ? head.slice(0, 9) : (await readFile(path.join(vrioApiRoot, ".git", reference), "utf8").catch(() => "(unknown)")).trim().slice(0, 9);
    const template = await readFile(path.join(vrioApiRoot, "template.yaml"), "utf8");
    apiRoutes = readTemplateRoutes(template);
    const expectedRoutes = countApiEventsIndependently(template);
    if (apiRoutes.length !== expectedRoutes) {
      mismatches.push(`vrio-api/template.yaml: API events counted ${String(expectedRoutes)}, parsed ${String(apiRoutes.length)}`);
    }
    for (const handler of new Set(apiRoutes.map((route) => route.handler))) {
      const handlerFile = `${handler.replace(/\.[A-Za-z]+$/, "")}.js`;
      const handlerSource = await readFile(path.join(vrioApiRoot, handlerFile), "utf8").catch(() => undefined);
      if (handlerSource === undefined) {
        mismatches.push(`vrio-api: handler file missing for ${handler}`);
        continue;
      }
      const assignments: ForwardAssignment[] = [];
      for (const file of [handlerFile, ...requiredLibraries(handlerSource)]) {
        const source = await readFile(path.join(vrioApiRoot, file), "utf8").catch(() => undefined);
        if (source === undefined) {
          continue;
        }
        const parsed = readForwardAssignments(file, source);
        const expected = countForwardAssignmentsIndependently(source);
        if (parsed.length !== expected) {
          mismatches.push(`vrio-api/${file}: forwarding assignments counted ${String(expected)}, parsed ${String(parsed.length)}`);
        }
        assignments.push(...parsed);
        const stores = [
          /client-dynamodb|DynamoDB/.test(source) ? "DynamoDB" : "",
          /mysql2|rds-signer/.test(source) ? "MySQL direct" : "",
          /client-s3|\bs3\b/.test(source) ? "S3" : "",
          /lib\/vault|vault\./.test(source) ? "Payments Vault" : "",
        ].filter((store) => store !== "");
        if (stores.length > 0) {
          vrioApiStores.set(file, stores);
        }
      }
      forwardsByHandler.set(handler, assignments);
    }
    const dereferencedDirectory = path.join(vrioApiRoot, "schema_dereferences");
    for (const entry of (await readdir(dereferencedDirectory).catch(() => [] as string[])).filter((name) => name.endsWith(".json")).sort()) {
      apiSchemas.set(entry.replace(/\.json$/, ""), readSchemaFields(await readFile(path.join(dereferencedDirectory, entry), "utf8")));
    }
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
      [
        "source_file",
        "function",
        "line",
        "kind",
        "commented_out",
        "field",
        "name",
        "input_type",
        "required",
        "admin_only",
        "editable",
        "column_offered",
        "column_default",
        "export",
        "query",
        "description",
      ],
      fields.map((entry) => [
        entry.sourceFile,
        entry.enclosingFunction,
        entry.line,
        entry.kind,
        entry.commentedOut ? "TRUE" : "FALSE",
        entry.field,
        entry.displayName,
        entry.inputType,
        entry.required,
        entry.adminOnly,
        entry.editable,
        entry.columnOffered,
        entry.columnDefault,
        entry.exportQuery,
        entry.query,
        entry.description,
      ]),
    ),
  );
  const liveMetrics = metrics.filter((entry) => !entry.commentedOut);
  const usedBy = new Map<string, string[]>();
  for (const report of finalReports) {
    for (const dimension of report.dimensions) {
      usedBy.set(dimension, [...(usedBy.get(dimension) ?? []), report.identifier]);
    }
  }
  await writeFile(
    path.join(outputDirectory, "reports.csv"),
    csv(
      ["source_file", "line", "identifier", "title", "category_id", "model", "tables", "date_field", "stock", "active", "dimensions_declared", "dimensions_after_migrations", "live_metrics", "migrations_changing_it"],
      reports.map((report) => [
        report.sourceFile,
        report.line,
        report.identifier,
        report.title,
        report.categoryId,
        report.model,
        report.tables,
        report.dateField,
        report.stock,
        report.active,
        report.dimensions.length,
        (finalDimensions.get(report.identifier) ?? []).length,
        liveMetrics.filter((metric) => metric.reportIdentifier === report.identifier).length,
        changingMigrations(report.identifier, "reports"),
      ]),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "report-dimensions.csv"),
    csv(
      ["report_identifier", "position", "dimension", "title", "in_catalog", "origin"],
      finalReports.flatMap((report) =>
        report.dimensions.map((dimension, index) => [
          report.identifier,
          index + 1,
          dimension,
          catalog.get(dimension)?.last.title ?? "",
          catalog.has(dimension) ? "TRUE" : "FALSE",
          reports.find((declared) => declared.identifier === report.identifier)?.dimensions.includes(dimension) === true
            ? "declared"
            : "added by migration",
        ]),
      ),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "report-metrics.csv"),
    csv(
      ["source_file", "line", "report_identifier", "column_select", "commented_out", "title", "type", "default", "dynamic", "group", "query", "formula", "formula_total", "tip", "migrations_changing_it"],
      metrics.map((metric) => [
        metric.sourceFile,
        metric.line,
        metric.reportIdentifier,
        metric.select,
        metric.commentedOut ? "TRUE" : "FALSE",
        metric.title,
        metric.type,
        metric.isDefault,
        metric.dynamic,
        metric.group,
        metric.query,
        metric.formula,
        metric.formulaTotal,
        metric.tip,
        changingMigrations(metric.select, "columns"),
      ]),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "dimension-catalog.csv"),
    csv(
      ["dimension", "title", "group_expression", "table", "global", "first_defined_in", "last_defined_in", "definitions", "used_by_reports", "migrations_changing_it"],
      [...catalog.entries()].map(([url, entry]) => [
        url,
        entry.last.title,
        entry.last.groupExpression,
        entry.last.table,
        entry.last.global,
        entry.first.sourceFile,
        entry.last.sourceFile,
        entry.definitions,
        (usedBy.get(url) ?? []).length,
        changingMigrations(url, "filters"),
      ]),
    ),
  );

  const live = fields.filter((entry) => !entry.commentedOut);
  const routableEndpoints = new Set(methods.map((entry) => `${entry.controller.toLowerCase()}/${entry.method.toLowerCase()}`));
  const paymentsPath = /\/(process|authorize|capture|complete|refund|void|reprocess|cards|payment_tokens)(\/|$)/;
  const apiRouteRows = apiRoutes.map((route) => {
    const assignments = forwardsByHandler.get(route.handler) ?? [];
    const exact = assignments.filter((assignment) => assignment.resource === route.path && (assignment.method === "" || assignment.method === route.method));
    const forwards = exact.length > 0 ? exact : assignments.filter((assignment) => assignment.resource === "");
    const endpoints = [...new Set(forwards.map((assignment) => sublyticsEndpointOf(assignment.url)))];
    const aliased = (endpoint: string): string => {
      const [controller = "", method = ""] = endpoint.split("/");
      return `${allowlist.aliases.get(controller) ?? controller}/${method}`;
    };
    return {
      route,
      match: assignments.length === 0 ? "does not forward" : exact.length > 0 ? "exact" : forwards.length > 0 ? "handler-level" : "none found",
      endpoints,
      notAllowed: endpoints.filter((endpoint) => !allowlist.endpoints.has(aliased(endpoint))),
      notInCode: endpoints.filter((endpoint) => !routableEndpoints.has(routedKeyOf(aliased(endpoint)) ?? aliased(endpoint))),
      owner: paymentsPath.test(route.path) ? "Vrio Payments" : "Vrio Config",
    };
  });
  await writeFile(
    path.join(outputDirectory, "vrio-api-endpoints.csv"),
    csv(
      ["method", "path", "function", "handler", "match", "forwards_to_sublytics", "not_on_legacy_allowlist", "not_in_sublytics_code", "proposed_owner"],
      apiRouteRows.map((row) => [
        row.route.method,
        row.route.path,
        row.route.function,
        row.route.handler,
        row.match,
        row.endpoints.join(" "),
        row.notAllowed.join(" "),
        row.notInCode.join(" "),
        row.owner,
      ]),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "vrio-api-schemas.csv"),
    csv(
      ["schema", "kind", "field", "type", "required", "money_like"],
      [...apiSchemas.entries()].flatMap(([schema, schemaFields]) =>
        schemaFields.map((field) => [
          schema,
          schema.startsWith("requests_") ? "request" : schema.startsWith("responses_") ? "response" : "other",
          field.path,
          field.type,
          field.required ? "TRUE" : "FALSE",
          isMoneyLikeField(field.path, field.type) ? "TRUE" : "FALSE",
        ]),
      ),
    ),
  );
  const moneyLikeFields = [...apiSchemas.values()].flat().filter((field) => isMoneyLikeField(field.path, field.type));
  const placeholderNames = [...new Set([...placeholderFiles.keys(), ...viaDataKeys.keys()])].sort();
  await writeFile(
    path.join(outputDirectory, "notice-placeholders.csv"),
    csv(
      ["placeholder", "spelling_group", "replaced_by", "occurrences", "files", "offered_in_editor", "stock_templates_using", "postback_senders_using"],
      placeholderNames.map((name) => {
        const perFile = placeholderFiles.get(name);
        return [
          `{${name}}`,
          placeholderGroup(name),
          perFile === undefined ? "data key" : "literal",
          perFile === undefined ? 0 : [...perFile.values()].reduce((total, count) => total + count, 0),
          [...(perFile?.keys() ?? viaDataKeys.get(name) ?? [])].map((file) => file.split("/").at(-1)?.replace(/\.php$/, "") ?? "").join(" "),
          editorPlaceholders.has(name) ? "TRUE" : "FALSE",
          [...stockTemplates.entries()].filter(([, names]) => names.has(name)).length,
          postbackCalls.filter((call) => call.placeholders.includes(name)).map((call) => call.function).join(" "),
        ];
      }),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "postbacks.csv"),
    csv(
      ["sender", "line", "url_settings", "placeholders_replaced"],
      postbackCalls.map((call) => [call.function, call.line, call.urlSettings.join(" "), call.placeholders.length]),
    ),
  );
  const producedBy = new Map<string, Set<string>>();
  for (const reference of eventReferences.filter((entry) => entry.role === "produce")) {
    const key = `${reference.sourceFile}::${reference.enclosingFunction}`;
    producedBy.set(key, new Set([...(producedBy.get(key) ?? []), reference.eventName.replace(/^EVENT_/, "")]));
  }
  const movementsBy = new Map<string, Set<string>>();
  for (const use of movementUses.filter((entry) => entry.role === "assigns or filters")) {
    const key = `${use.sourceFile}::${use.enclosingFunction}`;
    movementsBy.set(key, new Set([...(movementsBy.get(key) ?? []), movementTypes.get(use.typeId) ?? String(use.typeId)]));
  }
  const jobRows = jobs.map((job) => {
    const own = `application/controllers/${job.controller}.php::${job.method}`;
    const traced = traceCalls(own, job.calls, functionIndex, fileOfObject, frameworkObjects, traceDepth);
    const resolved = traced.reached;
    const unresolved = traced.notFollowed;
    const reach = [own, ...resolved];
    const collect = (pick: (key: string) => Iterable<string>): string[] => [...new Set(reach.flatMap((key) => [...pick(key)]))].sort();
    return {
      job,
      resolved,
      unresolved,
      events: collect((key) => producedBy.get(key) ?? []),
      movements: collect((key) => movementsBy.get(key) ?? []),
      slots: collect((key) => functionIndex.get(key)?.noticeSlots ?? []),
      external: collect((key) => functionIndex.get(key)?.external ?? []),
    };
  });
  await writeFile(
    path.join(outputDirectory, "batch-jobs.csv"),
    csv(
      ["controller", "method", "line", "lock_flags", "events_produced", "movement_types", "notice_slots", "external", "direct_calls", "functions_reached", "direct_calls_not_followed"],
      jobRows.map((row) => [
        row.job.controller,
        row.job.method,
        row.job.line,
        row.job.lockFlags.join(" "),
        row.events.join(" "),
        row.movements.join(" "),
        row.slots.join(" "),
        row.external.join(" "),
        row.job.calls.length,
        row.resolved.length,
        row.unresolved.join(" "),
      ]),
    ),
  );
  const usdTwins = new Set(moneyColumns.filter((column) => column.column.endsWith("_usd")).map((column) => `${column.table}.${column.column.replace(/_usd$/, "")}`));
  await writeFile(
    path.join(outputDirectory, "money-columns.csv"),
    csv(
      ["table", "column", "type", "role", "floating_point", "nullable", "default", "has_usd_copy", "origin"],
      moneyColumns.map((column) => [
        column.table,
        column.column,
        column.type,
        moneyColumnRole(column.column, column.type),
        /FLOAT|DOUBLE/.test(column.type) ? "TRUE" : "FALSE",
        column.nullable ? "TRUE" : "FALSE",
        column.defaultValue,
        usdTwins.has(`${column.table}.${column.column}`) ? "TRUE" : "FALSE",
        column.origin,
      ]),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "movement-types.csv"),
    csv(
      ["id", "name", "assign_or_filter_sites", "compare_sites", "functions_assigning_or_filtering"],
      [...movementTypes.entries()].map(([id, name]) => {
        const uses = movementUses.filter((use) => use.typeId === id);
        return [
          id,
          name,
          uses.filter((use) => use.role === "assigns or filters").length,
          uses.filter((use) => use.role === "compares").length,
          [...new Set(uses.filter((use) => use.role === "assigns or filters").map((use) => `${use.sourceFile.split("/").at(-1)?.replace(/\.php$/, "") ?? ""}::${use.enclosingFunction}`))].sort().join(" "),
        ];
      }),
    ),
  );
  const gatewayVerbs = /process|authori[sz]e|capture|refund|void|reprocess|complete|3ds|paypal|afterpay|sezzle|klarna/i;
  const moneyActions = methods.filter((entry) => /^do(refund|void|chargeback|reverse|changeprice|applybalance|processcash|addcredit|editbalance|reprocess|capture|authori[sz]e|alert|process|complete|returnedcheck)/i.test(entry.method));
  await writeFile(
    path.join(outputDirectory, "money-actions.csv"),
    csv(
      ["controller", "method", "also_api", "executes_at_gateway", "proposed_owner"],
      moneyActions.map((entry) => {
        const atGateway = gatewayVerbs.test(entry.method) && !/cash|alert|chargeback|reverse|reward|check/i.test(entry.method);
        return [
          entry.controller,
          entry.method,
          entry.applicationProgrammingInterfaceVerbs.length > 0 ? "TRUE" : "FALSE",
          atGateway ? "TRUE" : "FALSE",
          atGateway ? "Vrio Payments executes; Vrio Config decides and records" : "Vrio Config",
        ];
      }),
    ),
  );
  const amountColumns = moneyColumns.filter((column) => moneyColumnRole(column.column, column.type) === "amount");
  const amountNames = new Set(amountColumns.map((column) => column.column));
  await writeFile(
    path.join(outputDirectory, "tenant-branches.csv"),
    csv(
      ["source_file", "function", "line", "kind", "gate", "names", "negated", "condition"],
      tenantGates.map((gate) => [gate.sourceFile, gate.enclosingFunction, gate.line, gate.kind, gate.gate, gate.names.join(" "), gate.negated ? "TRUE" : "FALSE", gate.condition]),
    ),
  );
  const tenantNames = new Map<string, TenantGate[]>();
  for (const gate of tenantGates.filter((entry) => entry.kind === "named merchant")) {
    for (const raw of gate.names.filter((name) => !name.startsWith("("))) {
      const name = tenantNameOf(raw);
      tenantNames.set(name, [...(tenantNames.get(name) ?? []), gate]);
    }
  }
  const legacyAllowed = new Set(allowlist.subdomains.map((name) => name.toLowerCase()));
  const tenantRows = [...tenantNames.entries()]
    .map(([name, gates]) => ({
      name,
      classification: environmentNames.has(name) ? "environment" : "merchant",
      branches: gates.length,
      files: new Set(gates.map((gate) => gate.sourceFile)).size,
      functions: new Set(gates.map((gate) => `${gate.sourceFile}::${gate.enclosingFunction}`)).size,
      negated: gates.filter((gate) => gate.negated).length,
      legacyApi: legacyAllowed.has(name),
    }))
    .sort((left, right) => right.branches - left.branches || left.name.localeCompare(right.name));
  await writeFile(
    path.join(outputDirectory, "tenant-rollup.csv"),
    csv(
      ["name", "classification", "branches", "files", "functions", "negated_branches", "in_legacy_api_allowlist"],
      tenantRows.map((row) => [row.name, row.classification, row.branches, row.files, row.functions, row.negated, row.legacyApi ? "TRUE" : "FALSE"]),
    ),
  );
  const webhookConnector = "libraries/connection/Webhookv2.php";
  await writeFile(
    path.join(outputDirectory, "event-types.csv"),
    csv(
      ["event", "id", "producer_sites", "consumer_connectors", "in_merchant_webhooks", "consumers"],
      eventTypes.map((type) => {
        const references = eventReferences.filter((reference) => reference.eventName === type.name);
        const consumers = [...new Set(references.filter((reference) => reference.role === "consume").map((reference) => reference.sourceFile.split("/").at(-1)?.replace(/\.php$/, "") ?? ""))].sort();
        return [
          type.name,
          type.id,
          references.filter((reference) => reference.role === "produce").length,
          consumers.length,
          references.some((reference) => reference.role === "consume" && reference.sourceFile.endsWith(webhookConnector)) ? "TRUE" : "FALSE",
          consumers.join(" "),
        ];
      }),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "event-references.csv"),
    csv(
      ["source_file", "function", "line", "event", "role"],
      eventReferences.map((reference) => [reference.sourceFile, reference.enclosingFunction, reference.line, reference.eventName, reference.role]),
    ),
  );
  const slotDeclarations = new Map<string, string[]>();
  for (const entry of live.filter((definition) => /_responder_id$/.test(definition.field))) {
    slotDeclarations.set(entry.field, [...(slotDeclarations.get(entry.field) ?? []), `${entry.sourceFile.split("/").at(-1) ?? ""}::${entry.enclosingFunction}`]);
  }
  const slotUses = new Map<string, number>();
  for (const [slot, count] of responderSlotUses) {
    const real = responderSlotAliases.get(slot) ?? slot;
    slotUses.set(real, (slotUses.get(real) ?? 0) + count);
  }
  const slotNames = [...new Set([...slotDeclarations.keys(), ...slotUses.keys()])].sort();
  await writeFile(
    path.join(outputDirectory, "notice-slots.csv"),
    csv(
      ["slot", "declared", "declared_in", "uses_in_code", "aliases", "label"],
      slotNames.map((slot) => [
        slot,
        slotDeclarations.has(slot) ? "TRUE" : "FALSE",
        [...new Set(slotDeclarations.get(slot) ?? [])].join(" "),
        slotUses.get(slot) ?? 0,
        [...responderSlotAliases].filter(([, original]) => original === slot).map(([alias]) => alias).join(" "),
        live.find((definition) => definition.field === slot)?.displayName ?? "",
      ]),
    ),
  );
  const endpointKey = (controller: string, method: string): string => `${controller.toLowerCase()}/${method.toLowerCase()}`;
  const routable = new Map(methods.map((entry) => [endpointKey(entry.controller, entry.method), entry]));
  const specByKey = new Map<string, typeof specOperations>();
  for (const operation of specOperations) {
    const key = endpointKey(operation.controller, operation.method);
    specByKey.set(key, [...(specByKey.get(key) ?? []), operation]);
  }
  const endpointKeys = [
    ...new Set([
      ...methods.filter((entry) => entry.applicationProgrammingInterfaceVerbs.length > 0).map((entry) => endpointKey(entry.controller, entry.method)),
      ...allowlist.endpoints.keys(),
      ...specByKey.keys(),
    ]),
  ].sort();
  const endpointRows = endpointKeys.map((key) => {
    const routedTo = routedKeyOf(key);
    const method = routable.get(routedTo ?? key);
    const codeVerbs = method?.applicationProgrammingInterfaceVerbs ?? [];
    const allowVerbs = allowlist.endpoints.get(key) ?? [];
    const spec = specByKey.get(key) ?? [];
    return {
      key,
      routedTo: routedTo ?? "",
      routable: method !== undefined,
      codeVerbs,
      allowVerbs,
      specVerbs: [...new Set(spec.map((operation) => operation.verb))],
      specPaths: spec.map((operation) => operation.path),
    };
  });
  await writeFile(
    path.join(outputDirectory, "api-endpoints.csv"),
    csv(
      ["endpoint", "routed_to", "routable_in_code", "code_api_verbs", "legacy_allowlist_verbs", "spec_verbs", "spec_paths", "in_code_api", "in_allowlist", "in_spec"],
      endpointRows.map((row) => [
        row.key,
        row.routedTo,
        row.routable ? "TRUE" : "FALSE",
        row.codeVerbs.join(" "),
        row.allowVerbs.join(" "),
        row.specVerbs.join(" "),
        row.specPaths.join(" "),
        row.codeVerbs.length > 0 ? "TRUE" : "FALSE",
        row.allowVerbs.length > 0 ? "TRUE" : "FALSE",
        row.specVerbs.length > 0 ? "TRUE" : "FALSE",
      ]),
    ),
  );
  const controllersInCode = new Set(methods.map((entry) => entry.controller.toLowerCase()));
  const routeRows = routes.map((route) => {
    const target = route.kind === "setting" ? "" : controllerMethodOfRoute(route.to.toLowerCase());
    const [targetController = ""] = target.split("/");
    return {
      route,
      targetControllerExists: route.kind === "setting" ? "" : controllersInCode.has(targetController) ? "TRUE" : "FALSE",
      targetMethodExists: route.kind === "setting" || target.includes("$") ? "" : routable.has(target) ? "TRUE" : "FALSE",
    };
  });
  await writeFile(
    path.join(outputDirectory, "routes.csv"),
    csv(
      ["from", "to", "kind", "line", "target_controller_exists", "target_method_exists"],
      routeRows.map((row) => [row.route.from, row.route.to, row.route.kind, row.route.line, row.targetControllerExists, row.targetMethodExists]),
    ),
  );
  await writeFile(
    path.join(outputDirectory, "api-spec-operations.csv"),
    csv(
      ["path", "verb", "endpoint", "operation_id", "tags", "parameters", "request_fields", "response_fields"],
      specOperations.map((operation) => [
        operation.path,
        operation.verb,
        endpointKey(operation.controller, operation.method),
        operation.operationId,
        operation.tags.join(" "),
        operation.parameters.join("; "),
        operation.requestFields.join(" "),
        operation.responseFields.join(" "),
      ]),
    ),
  );
  const countRows = (test: (row: (typeof endpointRows)[number]) => boolean): number => endpointRows.filter(test).length;
  const derivedFieldSets = readDerivedFieldSets(await readFile(path.join(applicationDirectory, "libraries", "config", "Fields.php"), "utf8"));
  const definitionsOf = (file: string, functionName: string): FieldDefinition[] =>
    live.filter((entry) => entry.sourceFile.endsWith(file) && entry.enclosingFunction === functionName);
  const exportRows = exportCalls.map((call) => {
    const own = definitionsOf(call.fieldSourceFile, call.fieldSourceFunction);
    const derived = own.length === 0 && call.fieldSourceFile.endsWith("Fields.php") ? derivedFieldSets.get(call.fieldSourceFunction) : undefined;
    const source =
      derived === undefined
        ? own
        : definitionsOf(derived.baseFile, derived.base).filter((entry) => !derived.removed.includes(entry.field));
    const exported = source.filter((entry) => entry.adminOnly === "TRUE" || entry.columnOffered === "TRUE");
    const conditional = source.filter(
      (entry) => entry.adminOnly !== "TRUE" && !["", "TRUE", "FALSE", "NULL"].includes(entry.columnOffered),
    );
    return {
      call,
      derivedFrom: derived === undefined ? "" : `${derived.baseFile.split("/").at(-1) ?? ""}::${derived.base} minus ${String(derived.removed.length)}`,
      definitions: source.length,
      exported: exported.length,
      conditional: conditional.length,
      adminOnly: exported.filter((entry) => entry.adminOnly === "TRUE").length,
    };
  });
  await writeFile(
    path.join(outputDirectory, "exports.csv"),
    csv(
      ["controller", "method", "line", "export_name", "field_source_file", "field_source_function", "derived_from", "field_definitions", "exported_columns", "of_which_admin_only", "conditional_columns"],
      exportRows.map((row) => [
        row.call.controller,
        row.call.method,
        row.call.line,
        row.call.exportName,
        row.call.fieldSourceFile,
        row.call.fieldSourceFunction,
        row.derivedFrom,
        row.definitions,
        row.exported,
        row.adminOnly,
        row.conditional,
      ]),
    ),
  );
  const isConditional = (value: string): boolean => !["", "TRUE", "FALSE", "NULL"].includes(value);
  const summary = {
    vrioApi: {
      present: vrioApiPresent,
      commit: vrioApiCommit,
      routes: apiRoutes.length,
      handlers: forwardsByHandler.size,
      byMatch: Object.fromEntries([...new Set(apiRouteRows.map((row) => row.match))].sort().map((match) => [match, apiRouteRows.filter((row) => row.match === match).length])),
      routesForwardingToMissingSublyticsMethods: apiRouteRows.filter((row) => row.notInCode.length > 0).map((row) => `${row.route.method} ${row.route.path} -> ${row.notInCode.join(" ")}`),
      routesForwardingOutsideLegacyAllowlist: apiRouteRows.filter((row) => row.notAllowed.length > 0).length,
      byOwner: Object.fromEntries(["Vrio Config", "Vrio Payments"].map((owner) => [owner, apiRouteRows.filter((row) => row.owner === owner).length])),
      ownStores: Object.fromEntries(vrioApiStores),
      schemas: apiSchemas.size,
      requestSchemas: [...apiSchemas.keys()].filter((name) => name.startsWith("requests_")).length,
      responseSchemas: [...apiSchemas.keys()].filter((name) => name.startsWith("responses_")).length,
      schemaFields: [...apiSchemas.values()].reduce((total, schemaFields) => total + schemaFields.length, 0),
      moneyLikeFieldsByType: Object.fromEntries([...new Set(moneyLikeFields.map((field) => field.type || "(untyped)"))].sort().map((type) => [type, moneyLikeFields.filter((field) => (field.type || "(untyped)") === type).length])),
    },
    noticesAndPostbacks: {
      placeholders: placeholderNames.length,
      replacedAsLiterals: placeholderFiles.size,
      replacedThroughDataKeys: viaDataKeys.size,
      spellingGroupsWithVariants: [...new Set(placeholderNames.map(placeholderGroup))].filter((group) => placeholderNames.filter((name) => placeholderGroup(name) === group).length > 1).length,
      offeredInEditor: editorPlaceholders.size,
      stockTemplates: stockTemplates.size,
      unreplacedInStockTemplates,
      trackingPlaceholdersBuiltInLoop: "{tracking1} to {tracking20} are added in a loop in Sublyticsbilling (postbacks), not as literals",
      postbackSenders: postbackCalls.map((call) => `${call.function} (${String(call.placeholders.length)} placeholders)`),
      postbackRequest: "POST, or GET when the URL starts with [GET]; one-second timeout; response code and text stored on the postback record",
      noticeTypes: Object.fromEntries(readLookupValues(schemaDump, "responder_type")),
      timedNoticeTriggers: Object.fromEntries(readLookupValues(schemaDump, "responder_trigger_type")),
    },
    staffAlerts: {
      notificationMethods: Object.fromEntries(readLookupValues(schemaDump, "notification_methods")),
      usedBy: "staff alerts (report metric against a threshold), scheduled report deliveries, payment-router capacity alerts",
      alertDefinitionFields: live.filter((entry) => entry.sourceFile.endsWith("libraries/config/Fields.php") && entry.enclosingFunction === "alert").length,
      generatedFiles: "no PDF or document generation in the code or composer.json; files are CSV exports, Google Sheets exports, S3 part files and CSV import templates",
    },
    batchJobs: {
      jobs: jobs.length,
      byController: Object.fromEntries(jobControllers.map((controller) => [controller, jobs.filter((job) => job.controller === controller).length])),
      withLockFlag: jobs.filter((job) => job.lockFlags.length > 0).length,
      distinctLockFlags: new Set(jobs.flatMap((job) => job.lockFlags)).size,
      producingEvents: jobRows.filter((row) => row.events.length > 0).length,
      touchingMovementTypes: jobRows.filter((row) => row.movements.length > 0).length,
      usingNoticeSlots: jobRows.filter((row) => row.slots.length > 0).length,
      callingOutside: jobRows.filter((row) => row.external.length > 0).length,
      callsTotal: jobRows.reduce((total, row) => total + row.job.calls.length, 0),
      traceDepth,
      functionsReached: jobRows.reduce((total, row) => total + row.resolved.length, 0),
      directCallsNotFollowed: jobRows.reduce((total, row) => total + row.unresolved.length, 0),
      triggerSource: "outside the repository: something calls /batch/trigger/<job>; Batch::trigger posts to every domain in the parameter /admin/clients/domains",
    },
    money: {
      moneyColumns: moneyColumns.length,
      byType: Object.fromEntries([...new Set(moneyColumns.map((column) => column.type))].sort().map((type) => [type, moneyColumns.filter((column) => column.type === type).length])),
      amountColumns: amountColumns.length,
      rateOrPercentageColumns: moneyColumns.length - amountColumns.length,
      floatingPointColumns: moneyColumns.filter((column) => /FLOAT|DOUBLE/.test(column.type)).map((column) => `${column.table}.${column.column} ${column.type}`),
      amountColumnsWithUsdCopy: usdTwins.size,
      amountColumnsDefaultingToZero: amountColumns.filter((column) => /^'0(\.0+)?'$/.test(column.defaultValue)).length,
      amountColumnsNotNullWithoutDefault: amountColumns.filter((column) => !column.nullable && column.defaultValue === "").length,
      movementTypes: Object.fromEntries(movementTypes),
      movementTypesNeverReferenced: [...movementTypes.entries()].filter(([id]) => !movementUses.some((use) => use.typeId === id)).map(([, name]) => name),
      moneyActions: moneyActions.length,
      moneyActionsAlsoApi: moneyActions.filter((entry) => entry.applicationProgrammingInterfaceVerbs.length > 0).length,
      reportFormulasParsingFormattedMoney: metrics.filter((metric) => !metric.commentedOut && /str_replace\(\s*\[\s*\\?'\$/.test(`${metric.formula} ${metric.formulaTotal}`)).length,
      reportMetricsSummingAmountColumns: metrics.filter((metric) => !metric.commentedOut && /SUM\(/i.test(metric.query) && [...amountNames].some((name) => metric.query.includes(name))).length,
    },
    tenantBranches: {
      gates: tenantGates.length,
      byKind: Object.fromEntries((["named merchant", "interface", "environment", "domain"] as const).map((kind) => [kind, tenantGates.filter((gate) => gate.kind === kind).length])),
      byGate: Object.fromEntries([...new Set(tenantGates.map((gate) => gate.gate))].sort().map((gate) => [gate, tenantGates.filter((entry) => entry.gate === gate).length])),
      namedMerchants: tenantRows.filter((row) => row.classification === "merchant").length,
      namedEnvironments: tenantRows.filter((row) => row.classification === "environment").length,
      merchantBranches: tenantRows.filter((row) => row.classification === "merchant").reduce((total, row) => total + row.branches, 0),
      merchantsAlsoOnLegacyApi: tenantRows.filter((row) => row.classification === "merchant" && row.legacyApi).length,
      unresolvedNames: [...new Set(tenantGates.flatMap((gate) => gate.names).filter((name) => name.startsWith("(")))].sort(),
      environmentList: [...environmentNames].sort(),
    },
    events: {
      eventTypes: eventTypes.length,
      references: eventReferences.length,
      producerSites: eventReferences.filter((reference) => reference.role === "produce").length,
      consumerReferences: eventReferences.filter((reference) => reference.role === "consume").length,
      otherReferences: eventReferences.filter((reference) => reference.role === "other").length,
      typesWithNoProducer: eventTypes.filter((type) => !eventReferences.some((reference) => reference.eventName === type.name && reference.role === "produce")).map((type) => type.name),
      consumingConnectors: new Set(eventReferences.filter((reference) => reference.role === "consume").map((reference) => reference.sourceFile)).size,
      typesInMerchantWebhooks: new Set(eventReferences.filter((reference) => reference.role === "consume" && reference.sourceFile.endsWith(webhookConnector)).map((reference) => reference.eventName)).size,
      typesNotInMerchantWebhooks: eventTypes.filter((type) => !eventReferences.some((reference) => reference.eventName === type.name && reference.role === "consume" && reference.sourceFile.endsWith(webhookConnector))).map((type) => type.name),
    },
    notices: {
      slots: slotNames.length,
      declaredSlots: slotDeclarations.size,
      aliasesResolved: responderSlotAliases.size,
      usedButNotDeclared: slotNames.filter((slot) => !slotDeclarations.has(slot) && (slotUses.get(slot) ?? 0) > 0),
      declaredButUnused: slotNames.filter((slot) => slotDeclarations.has(slot) && (slotUses.get(slot) ?? 0) === 0),
    },
    routes: {
      total: routes.length,
      settings: routes.filter((route) => route.kind === "setting").length,
      exact: routes.filter((route) => route.kind === "exact").length,
      patterns: routes.filter((route) => route.kind === "pattern").length,
      targetsMissing: routeRows.filter((row) => row.targetControllerExists === "FALSE" || row.targetMethodExists === "FALSE").map((row) => row.route.from),
    },
    legacyApi: {
      endpoints: endpointRows.length,
      routedElsewhere: countRows((row) => row.routedTo !== "" && row.routedTo !== row.key),
      inCodeApi: countRows((row) => row.codeVerbs.length > 0),
      inAllowlist: countRows((row) => row.allowVerbs.length > 0),
      inSpec: countRows((row) => row.specVerbs.length > 0),
      allThree: countRows((row) => row.codeVerbs.length > 0 && row.allowVerbs.length > 0 && row.specVerbs.length > 0),
      codeApiNotAllowed: countRows((row) => row.codeVerbs.length > 0 && row.allowVerbs.length === 0),
      allowedNotInCodeApi: countRows((row) => row.allowVerbs.length > 0 && row.codeVerbs.length === 0),
      allowedNotRoutable: countRows((row) => row.allowVerbs.length > 0 && !row.routable),
      allowedUndocumented: countRows((row) => row.allowVerbs.length > 0 && row.specVerbs.length === 0),
      documentedNotAllowed: countRows((row) => row.specVerbs.length > 0 && row.allowVerbs.length === 0),
      documentedNotRoutable: countRows((row) => row.specVerbs.length > 0 && !row.routable),
      specOperations: specOperations.length,
      allowedSubdomains: allowlist.subdomains,
      aliases: Object.fromEntries(allowlist.aliases),
    },
    exports: {
      exportCalls: exportCalls.length,
      controllersWithExports: new Set(exportCalls.map((call) => call.controller)).size,
      distinctFieldSources: new Set(exportCalls.map((call) => `${call.fieldSourceFile}::${call.fieldSourceFunction}`)).size,
      callsWithNoFieldDefinitions: exportRows.filter((row) => row.definitions === 0).length,
      callsWithNoFieldDefinitionsList: exportRows.filter((row) => row.definitions === 0).map((row) => `${row.call.controller}::${row.call.method} -> ${row.call.fieldSourceFunction}`),
      exportedColumns: exportRows.reduce((total, row) => total + row.exported, 0),
      exportedAdminOnlyColumns: exportRows.reduce((total, row) => total + row.adminOnly, 0),
    },
    reports: {
      reportFiles: reportFiles.length,
      reports: reports.length,
      activeReports: reports.filter((report) => report.active === "1" || report.active === "TRUE").length,
      metricDefinitions: metrics.length,
      liveMetricDefinitions: liveMetrics.length,
      distinctLiveMetrics: new Set(liveMetrics.map((metric) => metric.select)).size,
      dimensionDefinitionsInMigrations: dimensionDefinitions.length,
      dimensionsInCatalog: catalog.size,
      dimensionsUsedByReports: usedBy.size,
      reportDimensionReferencesDeclared: reports.reduce((total, report) => total + report.dimensions.length, 0),
      reportDimensionReferencesAfterMigrations: finalReports.reduce((total, report) => total + report.dimensions.length, 0),
      dimensionChangeCalls,
      unresolvedDimensionChangeCalls,
      dimensionAddsInMigrations: dimensionChanges.filter((change) => change.action === "add").length,
      dimensionDeletesInMigrations: dimensionChanges.filter((change) => change.action === "delete").length,
      referencesMissingFromCatalog: missingDimensions.length,
      missingFromCatalog: [...new Set(missingDimensions.map((entry) => entry.dimension))].sort(),
    },
    extractedAt: new Date().toISOString(),
    sublyticsCommit,
    controllers: controllerFiles.length,
    routableMethods: methods.length,
    screenMethods: methods.filter((entry) => entry.pages.length > 0).length,
    distinctPages: new Set(methods.flatMap((entry) => entry.pages)).size,
    methodsAlsoServedAsApi: methods.filter((entry) => entry.applicationProgrammingInterfaceVerbs.length > 0).length,
    fieldDefinitions: fields.length,
    fieldDefinitionsCountedIndependently: expectedFieldCount,
    commentedOutFieldDefinitions: fields.filter((entry) => entry.commentedOut).length,
    liveFieldDefinitions: live.length,
    liveByKind: Object.fromEntries(
      (["form field", "list column", "search filter"] as const).map((kind) => [
        kind,
        live.filter((entry) => entry.kind === kind).length,
      ]),
    ),
    distinctLiveFieldNames: new Set(live.map((entry) => entry.field)).size,
    adminOnlyLiveFieldDefinitions: live.filter((entry) => entry.adminOnly === "TRUE").length,
    columns: {
      declaringDisplay: live.filter((entry) => entry.columnOffered !== "").length,
      offeredInPicker: live.filter((entry) => entry.columnOffered === "TRUE").length,
      offeredConditionally: live.filter((entry) => isConditional(entry.columnOffered)).length,
      onAtLoad: live.filter((entry) => entry.columnOffered === "TRUE" && entry.columnDefault === "TRUE").length,
      defaultConditional: live.filter((entry) => isConditional(entry.columnDefault)).length,
      defaultTenantSpecific: live.filter((entry) => entry.columnDefault.includes("check_subdomain")).length,
      withExport: live.filter((entry) => entry.exportQuery !== "").length,
      offeredByKind: Object.fromEntries(
        (["form field", "list column", "search filter"] as const).map((kind) => [
          kind,
          live.filter((entry) => entry.kind === kind && entry.columnOffered === "TRUE").length,
        ]),
      ),
    },
  };
  await writeFile(path.join(outputDirectory, "summary.json"), JSON.stringify(summary, null, 2) + "\n");
  process.stdout.write(JSON.stringify(summary, null, 2) + "\n");
}

await main();
