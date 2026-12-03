import { removeCommentsIndependently } from "./parse-sublytics.ts";

export interface ExportCall {
  readonly controller: string;
  readonly method: string;
  readonly line: number;
  readonly exportName: string;
  readonly fieldSourceFile: string;
  readonly fieldSourceFunction: string;
}

const exportCallPattern = /->export->export\(\s*([^,)]*)\s*(,[^;]*)?\)\s*;/g;
const functionDeclarationPattern = /function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/g;

export function countExportCalls(source: string): number {
  return [...removeCommentsIndependently(source).matchAll(/->export->export\(/g)].length;
}

export function listExportCalls(controller: string, source: string): ExportCall[] {
  const live = removeCommentsIndependently(source);
  const functions = [...live.matchAll(functionDeclarationPattern)].map((match) => ({ position: match.index, name: match[1] ?? "" }));
  return [...live.matchAll(exportCallPattern)].map((call) => {
    const position = call.index;
    const method = functions.filter((entry) => entry.position < position).at(-1)?.name ?? "(file level)";
    const firstArgument = (call[1] ?? "").trim();
    const candidates = exportNameCandidates(firstArgument);
    const exportName = candidates.length === 0 ? "(computed)" : candidates.join(" or ");
    const searchFields = /\$this->search_fields->(\w+)\(\s*\)/.exec(call[2] ?? "")?.[1];
    return {
      controller,
      method,
      line: live.slice(0, position).split("\n").length,
      exportName,
      fieldSourceFile: searchFields === undefined ? "libraries/config/Fields.php" : "libraries/config/fields/Search_fields.php",
      fieldSourceFunction: searchFields ?? candidates.at(-1) ?? "(computed)",
    };
  });
}

export interface DerivedFieldSet {
  readonly base: string;
  readonly baseFile: string;
  readonly removed: readonly string[];
}

export function readDerivedFieldSets(source: string): Map<string, DerivedFieldSet> {
  const live = removeCommentsIndependently(source);
  const declarations = [...live.matchAll(functionDeclarationPattern)];
  const derived = new Map<string, DerivedFieldSet>();
  declarations.forEach((declaration, index) => {
    const body = live.slice(declaration.index, declarations[index + 1]?.index ?? live.length);
    const delegated = /return\s+\$this->_ci->search_fields->(\w+)\(\s*\)\s*;/.exec(body)?.[1];
    if (delegated !== undefined) {
      derived.set(declaration[1] ?? "", { base: delegated, baseFile: "libraries/config/fields/Search_fields.php", removed: [] });
      return;
    }
    const base = /\$fields\s*=\s*\$this->(\w+)\(\s*\)\s*;/.exec(body)?.[1];
    if (base === undefined) {
      return;
    }
    const removedList = /\$remove\s*=\s*\[([^\]]*)\]/.exec(body)?.[1] ?? "";
    derived.set(declaration[1] ?? "", { base, baseFile: "libraries/config/Fields.php", removed: [...removedList.matchAll(/['"]([A-Za-z0-9_]+)['"]/g)].map((match) => match[1] ?? "") });
  });
  return derived;
}

export function exportNameCandidates(firstArgument: string): string[] {
  return [...firstArgument.matchAll(/['"]([A-Za-z0-9_]+)['"]/g)].map((match) => match[1] ?? "");
}
