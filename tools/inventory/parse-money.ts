import { removeCommentsIndependently } from "./parse-sublytics.ts";

export interface MoneyColumn {
  readonly table: string;
  readonly column: string;
  readonly type: string;
  readonly nullable: boolean;
  readonly defaultValue: string;
  readonly origin: string;
}

const typePattern = /^(decimal|float|double)(\(\s*\d+\s*(?:,\s*\d+\s*)?\))?/i;

function normalType(raw: string): string {
  return raw.replace(/\s+/g, "").toUpperCase();
}

export function readDumpMoneyColumns(dump: string): MoneyColumn[] {
  const columns: MoneyColumn[] = [];
  for (const table of dump.matchAll(/CREATE TABLE `(\w+)` \(([\s\S]*?)\n\) ENGINE/g)) {
    for (const line of (table[2] ?? "").split("\n")) {
      const match = /^\s*`(\w+)`\s+(.*?),?\s*$/.exec(line);
      const definition = match?.[2] ?? "";
      const type = typePattern.exec(definition)?.[0];
      if (match === null || type === undefined) {
        continue;
      }
      columns.push({
        table: table[1] ?? "",
        column: match[1] ?? "",
        type: normalType(type),
        nullable: !/NOT NULL/i.test(definition),
        defaultValue: /DEFAULT\s+('[^']*'|NULL|[\w.-]+)/i.exec(definition)?.[1] ?? "",
        origin: "2019 schema dump",
      });
    }
  }
  return columns;
}

export interface MoneyColumnChange {
  readonly sourceFile: string;
  readonly table: string;
  readonly column: string;
  readonly type: string;
}

const columnTypePattern = /[`'"]?(\w+)[`'"]?\s+(DECIMAL|FLOAT|DOUBLE)\b(\s*\(\s*\d+\s*(?:,\s*\d+\s*)?\))?/gi;
const tableContextPattern = /(?:ALTER\s+TABLE|CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?|add_column\(|modify_column\(|create_table\()\s*[`'"]?(\w+)/gi;
const nonColumnWords = new Set(["as", "cast", "convert", "returns", "to"]);

export function countMoneyTypeWords(source: string): number {
  return [...removeCommentsIndependently(source).matchAll(/\b(DECIMAL|FLOAT|DOUBLE)\b/gi)].length;
}

export function readMigrationMoneyChanges(
  sourceFile: string,
  source: string,
): { changes: MoneyColumnChange[]; definitions: number; casts: number; displayTypes: number } {
  const live = removeCommentsIndependently(source);
  const phpCasts = [...live.matchAll(/\(\s*(?:float|double)\s*\)/gi)].length;
  const displayTypes = [...live.matchAll(/['"]column_type['"]\s*=>\s*['"](?:float|double|decimal)['"]/gi)].length;
  const contexts = [...live.matchAll(tableContextPattern)].map((match) => ({ position: match.index, table: match[1] ?? "" }));
  const changes: MoneyColumnChange[] = [];
  let casts = phpCasts;
  let definitions = 0;
  for (const match of live.matchAll(columnTypePattern)) {
    const word = (match[1] ?? "").toLowerCase();
    if (nonColumnWords.has(word)) {
      casts += 1;
      continue;
    }
    definitions += 1;
    const before = contexts
      .filter((entry) => entry.position < match.index && match.index - entry.position < 1500)
      .filter((entry) => !live.slice(entry.position, match.index).includes(";"))
      .at(-1);
    const listVariable = before === undefined ? /\$(\w+)\s*=\s*\[[^;]*$/.exec(live.slice(Math.max(0, match.index - 6000), match.index))?.[1] : undefined;
    const tables: string[] = [];
    if (before !== undefined) {
      tables.push(before.table);
    } else if (listVariable !== undefined) {
      const rest = live.slice(match.index);
      const reassigned = new RegExp(`\\$${listVariable}\\s*=(?!=)`).exec(rest.slice(1));
      const scope = reassigned === null ? rest : rest.slice(0, reassigned.index + 1);
      const tracked = [listVariable, ...[...scope.matchAll(new RegExp(`\\$(\\w+)\\s*=\\s*array_merge\\([^;]*\\$${listVariable}\\b`, "g"))].map((alias) => alias[1] ?? "")];
      const names = tracked.map((name) => `\\$${name}\\b`).join("|");
      let pending = false;
      for (const step of scope.matchAll(new RegExp(`add_field\\(\\s*(?:${names})|create_table\\(\\s*['"](\\w+)['"]|(?:add_column|modify_column)\\(\\s*['"](\\w+)['"]\\s*,\\s*(?:${names})`, "g"))) {
        if (step[1] !== undefined) {
          if (pending) {
            tables.push(step[1]);
          }
          pending = false;
        } else if (step[2] !== undefined) {
          tables.push(step[2]);
        } else {
          pending = true;
        }
      }
    }
    const fallback = /(?:add_column|modify_column|create_table)\(\s*['"](\w+)['"]/.exec(live.slice(match.index, match.index + 6000))?.[1];
    if (tables.length === 0 && fallback !== undefined) {
      tables.push(fallback);
    }
    for (const table of tables.length === 0 ? ["(unknown)"] : [...new Set(tables)]) {
      changes.push({ sourceFile, table, column: match[1] ?? "", type: normalType(`${match[2] ?? ""}${match[3] ?? ""}`) });
    }
  }
  return { changes, definitions, casts, displayTypes };
}

export function applyMoneyChanges(base: readonly MoneyColumn[], changes: readonly MoneyColumnChange[]): MoneyColumn[] {
  const columns = new Map(base.map((column) => [`${column.table}.${column.column}`, column]));
  for (const change of changes) {
    if (change.table === "(unknown)") {
      continue;
    }
    const key = `${change.table}.${change.column}`;
    const known = columns.get(key);
    columns.set(key, {
      table: change.table,
      column: change.column,
      type: change.type,
      nullable: known?.nullable ?? true,
      defaultValue: known?.defaultValue ?? "",
      origin: known === undefined ? `added ${change.sourceFile}` : `${known.origin}; changed ${change.sourceFile}`,
    });
  }
  return [...columns.values()];
}

export function moneyColumnRole(column: string, type: string): "rate or percentage" | "amount" {
  return /perc|percent|rate|pct|ratio|weight|exchange/i.test(column) || /,\s*(?:[4-9]|1\d)\)$/.test(type) ? "rate or percentage" : "amount";
}

export interface MovementTypeUse {
  readonly sourceFile: string;
  readonly enclosingFunction: string;
  readonly typeId: number;
  readonly role: "assigns or filters" | "compares";
}

export function readMovementTypeUses(sourceFile: string, source: string): MovementTypeUse[] {
  const live = removeCommentsIndependently(source);
  const functions = [...live.matchAll(/function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)].map((match) => ({ position: match.index, name: match[1] ?? "" }));
  return [...live.matchAll(/['"]?transaction_type_id['"]?\s*(=>|===?|!==?|=)\s*['"]?(\d+)/g)].map((match) => ({
    sourceFile,
    enclosingFunction: functions.filter((entry) => entry.position < match.index).at(-1)?.name ?? "(file level)",
    typeId: Number(match[2]),
    role: match[1] === "=>" || match[1] === "=" ? "assigns or filters" : "compares",
  }));
}

export function readMovementTypes(dump: string, migrationSources: readonly string[]): Map<number, string> {
  const types = new Map<number, string>();
  const block = /INSERT INTO `transaction_type` VALUES\s*([\s\S]*?);/.exec(dump)?.[1] ?? "";
  for (const match of block.matchAll(/\((\d+),'([^']+)'/g)) {
    types.set(Number(match[1]), match[2] ?? "");
  }
  for (const source of migrationSources) {
    for (const match of removeCommentsIndependently(source).matchAll(/'transaction_type_id'\s*=>\s*(\d+)\s*,\s*'transaction_type_name'\s*=>\s*'([^']+)'/g)) {
      types.set(Number(match[1]), match[2] ?? "");
    }
  }
  return types;
}
