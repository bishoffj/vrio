import { findRecordCountMismatches, listRecords, removeCommentsIndependently, type RawRecord } from "./parse-sublytics.ts";

export interface ReportDefinition {
  readonly sourceFile: string;
  readonly line: number;
  readonly identifier: string;
  readonly title: string;
  readonly description: string;
  readonly categoryId: string;
  readonly model: string;
  readonly tables: string;
  readonly dateField: string;
  readonly stock: string;
  readonly active: string;
  readonly dimensions: readonly string[];
}

export interface ReportMetric {
  readonly sourceFile: string;
  readonly line: number;
  readonly reportIdentifier: string;
  readonly select: string;
  readonly commentedOut: boolean;
  readonly title: string;
  readonly type: string;
  readonly isDefault: string;
  readonly dynamic: string;
  readonly group: string;
  readonly query: string;
  readonly formula: string;
  readonly formulaTotal: string;
  readonly tip: string;
}

export interface DimensionDefinition {
  readonly sourceFile: string;
  readonly line: number;
  readonly url: string;
  readonly commentedOut: boolean;
  readonly title: string;
  readonly groupExpression: string;
  readonly nameExpression: string;
  readonly table: string;
  readonly global: string;
}

function text(record: RawRecord, key: string): string {
  return record.values.get(key)?.text ?? "";
}

function literalOrComputed(record: RawRecord, key: string): string {
  const value = record.values.get(key);
  if (record.unreadable !== "") {
    return record.unreadable;
  }
  return value === undefined ? "(absent)" : value.literal ? value.text : "(computed)";
}

export function functionBody(source: string, name: string): string {
  const start = new RegExp(`function\\s+${name}\\s*\\(`).exec(source);
  if (start === null) {
    return "";
  }
  const open = source.indexOf("{", start.index);
  if (open === -1) {
    return "";
  }
  let depth = 0;
  for (let index = open; index < source.length; index += 1) {
    const character = source[index];
    if (character === "'" || character === '"') {
      let end = index + 1;
      while (end < source.length && source[end] !== character) {
        end += source[end] === "\\" ? 2 : 1;
      }
      index = end;
    } else if (character === "{") {
      depth += 1;
    } else if (character === "}") {
      depth -= 1;
      if (depth === 0) {
        return source.slice(open + 1, index);
      }
    }
  }
  return source.slice(open + 1);
}

export interface ReportFile {
  readonly report: ReportDefinition | undefined;
  readonly metrics: readonly ReportMetric[];
  readonly mismatches: readonly string[];
}

export function readReportFile(sourceFile: string, source: string): ReportFile {
  const mismatches: string[] = [];
  const reportRecords = listRecords(source, "report_identifier").filter((record) => !record.commentedOut);
  if (reportRecords.length !== 1) {
    mismatches.push(`expected one live report definition, found ${String(reportRecords.length)}`);
  }
  const reportRecord = reportRecords[0];
  const identifier = reportRecord === undefined ? "(none)" : literalOrComputed(reportRecord, "report_identifier");
  const filtersBody = functionBody(removeCommentsIndependently(source), "filters");
  const dimensions = [...new Set([...filtersBody.matchAll(/['"]([A-Za-z_][A-Za-z0-9_]*)['"]/g)].map((match) => match[1] ?? ""))];
  const report: ReportDefinition | undefined =
    reportRecord === undefined
      ? undefined
      : {
          sourceFile,
          line: reportRecord.line,
          identifier,
          title: text(reportRecord, "report_title"),
          description: text(reportRecord, "report_description"),
          categoryId: text(reportRecord, "category_id"),
          model: text(reportRecord, "report_model"),
          tables: text(reportRecord, "report_table"),
          dateField: text(reportRecord, "report_date_filter"),
          stock: text(reportRecord, "report_stock"),
          active: text(reportRecord, "report_active"),
          dimensions,
        };
  const metricRecords = listRecords(source, "column_select");
  mismatches.push(...findRecordCountMismatches(source, metricRecords, "column_select"));
  const metrics = metricRecords.map((record) => ({
    sourceFile,
    line: record.line,
    reportIdentifier: identifier,
    select: literalOrComputed(record, "column_select"),
    commentedOut: record.commentedOut,
    title: text(record, "column_title"),
    type: text(record, "column_type"),
    isDefault: text(record, "column_default"),
    dynamic: text(record, "column_dynamic"),
    group: text(record, "column_group"),
    query: text(record, "column_query"),
    formula: text(record, "column_formula"),
    formulaTotal: text(record, "column_formula_total"),
    tip: text(record, "column_tip"),
  }));
  return { report, metrics, mismatches };
}

export function readDimensionDefinitions(sourceFile: string, source: string): { definitions: DimensionDefinition[]; mismatches: string[] } {
  const records = listRecords(source, "filter_url");
  return {
    definitions: records.map((record) => ({
      sourceFile,
      line: record.line,
      url: literalOrComputed(record, "filter_url"),
      commentedOut: record.commentedOut,
      title: text(record, "filter_title"),
      groupExpression: text(record, "filter_group"),
      nameExpression: text(record, "filter_name"),
      table: text(record, "filter_table"),
      global: text(record, "filter_global"),
    })),
    mismatches: findRecordCountMismatches(source, records, "filter_url"),
  };
}

export function findMissingDimensions(
  reports: readonly ReportDefinition[],
  catalog: ReadonlySet<string>,
): { readonly report: string; readonly dimension: string }[] {
  return reports.flatMap((report) =>
    report.dimensions.filter((dimension) => !catalog.has(dimension)).map((dimension) => ({ report: report.identifier, dimension })),
  );
}

export interface DimensionChange {
  readonly sourceFile: string;
  readonly report: string;
  readonly dimension: string;
  readonly action: "add" | "delete";
}

function bracketedFrom(source: string, open: number): string {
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
        return source.slice(open, index + 1);
      }
    }
  }
  return source.slice(open);
}

const changeCallPattern = /->report_init->(add_filter|delete_filter)\(\s*([^,)]+)\s*,\s*([^)]+)\)/g;

export function readDimensionChanges(sourceFile: string, source: string): { changes: DimensionChange[]; calls: number; unresolvedCalls: number } {
  const live = removeCommentsIndependently(source);
  const changes: DimensionChange[] = [];
  let calls = 0;
  let unresolvedCalls = 0;
  for (const call of live.matchAll(changeCallPattern)) {
    calls += 1;
    const action = call[1] === "add_filter" ? "add" : "delete";
    const reportArgument = (call[2] ?? "").trim();
    const dimensionArgument = (call[3] ?? "").trim();
    const reportLiteral = /^['"](_[A-Za-z0-9_]+)['"]$/.exec(reportArgument);
    const dimensionLiteral = /^['"]([A-Za-z_][A-Za-z0-9_]*)['"]$/.exec(dimensionArgument);
    if (reportLiteral !== null && dimensionLiteral !== null) {
      changes.push({ sourceFile, report: reportLiteral[1] ?? "", dimension: dimensionLiteral[1] ?? "", action });
      continue;
    }
    const reportVariable = /^\$(\w+)$/.exec(reportArgument)?.[1];
    const dimensionVariable = /^\$(\w+)$/.exec(dimensionArgument)?.[1];
    const before = live.slice(0, call.index);
    const loop =
      reportVariable === undefined || dimensionVariable === undefined
        ? undefined
        : [...before.matchAll(/foreach\s*\(\s*\$(\w+)\s+as\s+\$(\w+)\s*=>\s*\$\w+\s*\)/g)]
            .filter((candidate) => candidate[2] === reportVariable)
            .at(-1);
    const loopVariable = loop?.[1];
    const assignment =
      loopVariable === undefined
        ? undefined
        : [...before.matchAll(new RegExp(`\\$${loopVariable}\\s*=\\s*(\\[|\\$this->(\\w+)\\(\\s*\\))`, "g"))].at(-1);
    if (assignment === undefined) {
      unresolvedCalls += 1;
      continue;
    }
    const method = assignment[2];
    const methodBody = method === undefined ? "" : functionBody(live, method);
    const opening = /(?:return|\$\w+\s*=)\s*\[/.exec(methodBody);
    const array =
      method === undefined
        ? bracketedFrom(live, assignment.index + assignment[0].length - 1)
        : opening === null
          ? ""
          : bracketedFrom(methodBody, opening.index + opening[0].length - 1);
    const entries = [...array.matchAll(/['"](_[A-Za-z0-9_]+)['"]\s*=>\s*\[([^\]]*)\]/g)];
    if (entries.length === 0) {
      unresolvedCalls += 1;
      continue;
    }
    for (const entry of entries) {
      for (const dimension of (entry[2] ?? "").matchAll(/['"]([A-Za-z_][A-Za-z0-9_]*)['"]/g)) {
        changes.push({ sourceFile, report: entry[1] ?? "", dimension: dimension[1] ?? "", action });
      }
    }
  }
  return { changes, calls, unresolvedCalls };
}

export function applyDimensionChanges(declared: readonly string[], report: string, changes: readonly DimensionChange[]): string[] {
  const current = [...declared];
  for (const change of changes) {
    if (change.report !== report) {
      continue;
    }
    const position = current.indexOf(change.dimension);
    if (change.action === "add" && position === -1) {
      current.push(change.dimension);
    } else if (change.action === "delete" && position !== -1) {
      current.splice(position, 1);
    }
  }
  return current;
}
