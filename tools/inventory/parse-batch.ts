import { removeCommentsIndependently } from "./parse-sublytics.ts";

export interface FunctionSpan {
  readonly name: string;
  readonly visibility: string;
  readonly start: number;
  readonly end: number;
}

export function functionSpans(live: string): FunctionSpan[] {
  return [...live.matchAll(/(?:(public|private|protected)\s+)?(?:static\s+)?function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)].map((match) => {
    const open = live.indexOf("{", match.index);
    let depth = 0;
    let end = live.length;
    for (let index = open; index !== -1 && index < live.length; index += 1) {
      const character = live[index];
      if (character === "'" || character === '"') {
        let close = index + 1;
        while (close < live.length && live[close] !== character) {
          close += live[close] === "\\" ? 2 : 1;
        }
        index = close;
      } else if (character === "{") {
        depth += 1;
      } else if (character === "}") {
        depth -= 1;
        if (depth === 0) {
          end = index;
          break;
        }
      }
    }
    return { name: match[2] ?? "", visibility: match[1] ?? "public", start: match.index, end };
  });
}

export interface FunctionOutputs {
  readonly calls: readonly string[];
  readonly lockFlags: readonly string[];
  readonly noticeSlots: readonly string[];
  readonly external: readonly string[];
}

const externalMarkers: readonly (readonly [string, RegExp])[] = [
  ["http", /->curl->|new\s+Client\s*\(|->request\(\s*['"](?:GET|POST|PUT|PATCH|DELETE)/i],
  ["email", /sendgrid|->email->send\(|->send_email\(/i],
  ["sms", /twilio|->send_sms\(/i],
  ["aws", /->(?:s3|ssm|sqs|sns|lambda|firehose|kinesis)->/i],
];

export function readFunctionOutputs(body: string): FunctionOutputs {
  const objectCalls = [...body.matchAll(/\$this->(?:_ci->)?([a-z][a-z0-9_]*)->([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)].map((match) => `${match[1] ?? ""}::${match[2] ?? ""}`);
  const selfCalls = [...body.matchAll(/\$this->([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)].map((match) => `self::${match[1] ?? ""}`);
  const calls = [...objectCalls, ...selfCalls];
  return {
    calls: [...new Set(calls)],
    lockFlags: [...new Set([...body.matchAll(/['"]?([a-z][a-z0-9_]*_running)['"]?/g)].map((match) => match[1] ?? ""))],
    noticeSlots: [...new Set([...body.matchAll(/(?:['"]|->)([a-z][a-z0-9_]*_responder_id)\b/g)].map((match) => match[1] ?? ""))],
    external: externalMarkers.filter(([, pattern]) => pattern.test(body)).map(([name]) => name),
  };
}

export interface Job extends FunctionOutputs {
  readonly controller: string;
  readonly method: string;
  readonly line: number;
}

export function readJobs(controller: string, source: string): Job[] {
  const live = removeCommentsIndependently(source);
  return functionSpans(live)
    .filter((span) => span.visibility === "public" && !span.name.startsWith("_"))
    .map((span) => ({
      controller,
      method: span.name,
      line: live.slice(0, span.start).split("\n").length,
      ...readFunctionOutputs(live.slice(span.start, span.end)),
    }));
}

export function countJobsIndependently(source: string): number {
  const live = removeCommentsIndependently(source);
  const all = [...live.matchAll(/^\s*(public\s+|private\s+|protected\s+)?(static\s+)?function\s+&?\s*([A-Za-z_]\w*)/gm)];
  return all.filter((match) => match[1]?.trim() !== "private" && match[1]?.trim() !== "protected" && !(match[3] ?? "").startsWith("_")).length;
}

export function indexFunctionOutputs(sourceFile: string, source: string): Map<string, FunctionOutputs> {
  const live = removeCommentsIndependently(source);
  const index = new Map<string, FunctionOutputs>();
  for (const span of functionSpans(live)) {
    index.set(`${sourceFile}::${span.name}`, readFunctionOutputs(live.slice(span.start, span.end)));
  }
  return index;
}

export function traceCalls(
  startKey: string,
  startCalls: readonly string[],
  functionIndex: ReadonlyMap<string, FunctionOutputs>,
  fileOfObject: ReadonlyMap<string, string>,
  frameworkObjects: ReadonlySet<string>,
  depthLimit: number,
): { readonly reached: string[]; readonly notFollowed: string[] } {
  const resolve = (call: string, fromKey: string): string | undefined => {
    const [object = "", method = ""] = call.split("::");
    const file = object === "self" ? fromKey.slice(0, fromKey.lastIndexOf("::")) : fileOfObject.get(object);
    return file !== undefined && functionIndex.has(`${file}::${method}`) ? `${file}::${method}` : undefined;
  };
  const reached: string[] = [];
  const notFollowed: string[] = [];
  const visited = new Set<string>([startKey]);
  let frontier: { readonly key: string; readonly calls: readonly string[] }[] = [{ key: startKey, calls: startCalls }];
  for (let depth = 1; depth <= depthLimit && frontier.length > 0; depth += 1) {
    const next: { readonly key: string; readonly calls: readonly string[] }[] = [];
    for (const node of frontier) {
      for (const call of node.calls) {
        const target = resolve(call, node.key);
        if (target === undefined) {
          if (depth === 1 && !call.startsWith("self::") && !frameworkObjects.has(call.split("::")[0] ?? "")) {
            notFollowed.push(call);
          }
          continue;
        }
        if (!visited.has(target)) {
          visited.add(target);
          reached.push(target);
          next.push({ key: target, calls: functionIndex.get(target)?.calls ?? [] });
        }
      }
    }
    frontier = next;
  }
  return { reached, notFollowed };
}
