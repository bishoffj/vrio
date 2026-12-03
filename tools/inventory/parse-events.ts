import { removeCommentsIndependently } from "./parse-sublytics.ts";

export interface EventType {
  readonly name: string;
  readonly id: number;
}

export interface EventReference {
  readonly sourceFile: string;
  readonly enclosingFunction: string;
  readonly line: number;
  readonly eventName: string;
  readonly role: "produce" | "consume" | "other";
}

export function readEventTypes(modelSource: string): EventType[] {
  return [...removeCommentsIndependently(modelSource).matchAll(/const\s+(EVENT_[A-Z0-9_]+)\s*=\s*(\d+)\s*;/g)].map((match) => ({
    name: match[1] ?? "",
    id: Number(match[2]),
  }));
}

function closingParenthesis(source: string, open: number): number {
  let depth = 0;
  for (let index = open; index < source.length; index += 1) {
    const character = source[index];
    if (character === "'" || character === '"') {
      let end = index + 1;
      while (end < source.length && source[end] !== character) {
        end += source[end] === "\\" ? 2 : 1;
      }
      index = end;
    } else if (character === "(") {
      depth += 1;
    } else if (character === ")") {
      depth -= 1;
      if (depth === 0) {
        return index;
      }
    }
  }
  return source.length;
}

const producerCallPattern = /->(?:connect->store_push_event|push_event_m->add)\s*\(/g;

export function countProducerCalls(source: string): number {
  return [...removeCommentsIndependently(source).matchAll(producerCallPattern)].length;
}

export function readEventReferences(sourceFile: string, source: string, isConnector: boolean): { references: EventReference[]; producerCalls: number } {
  const live = removeCommentsIndependently(source);
  const producerSpans = [...live.matchAll(producerCallPattern)].map((call) => {
    const open = call.index + call[0].length - 1;
    return { start: open, end: closingParenthesis(live, open) };
  });
  const functions = [...live.matchAll(/function\s+&?\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)].map((match) => {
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
    return { name: match[1] ?? "", start: match.index, end };
  });
  const references = [...live.matchAll(/Push_event_m::(EVENT_[A-Z0-9_]+)/g)].map((match) => {
    const position = match.index;
    const enclosing = functions.filter((entry) => entry.start <= position && position <= entry.end).at(-1);
    const insideCall = producerSpans.some((span) => span.start < position && position < span.end);
    const assigned = /\$(\w+)\s*=\s*$/.exec(live.slice(Math.max(0, position - 80), position))?.[1];
    const passedOn =
      assigned !== undefined &&
      enclosing !== undefined &&
      producerSpans.some(
        (span) =>
          span.start > enclosing.start &&
          span.end <= enclosing.end &&
          new RegExp(`\\$${assigned}\\b`).test(live.slice(span.start, span.end)),
      );
    const role: EventReference["role"] = insideCall || passedOn ? "produce" : isConnector ? "consume" : "other";
    return {
      sourceFile,
      enclosingFunction: enclosing?.name ?? "(file level)",
      line: live.slice(0, position).split("\n").length,
      eventName: match[1] ?? "",
      role,
    };
  });
  return { references, producerCalls: producerSpans.length };
}

export function readResponderSlotUses(source: string): Map<string, number> {
  const uses = new Map<string, number>();
  for (const match of removeCommentsIndependently(source).matchAll(/(?:['"]|->)([a-z][a-z0-9_]*_responder_id)\b/g)) {
    const slot = match[1] ?? "";
    uses.set(slot, (uses.get(slot) ?? 0) + 1);
  }
  return uses;
}

export function readResponderSlotAliases(source: string): Map<string, string> {
  const aliases = new Map<string, string>();
  for (const match of removeCommentsIndependently(source).matchAll(/(?:\w+\.)?([a-z][a-z0-9_]*_responder_id)\s+as\s+([a-z][a-z0-9_]*_responder_id)\b/gi)) {
    const original = (match[1] ?? "").toLowerCase();
    const alias = (match[2] ?? "").toLowerCase();
    if (original !== alias) {
      aliases.set(alias, original);
    }
  }
  return aliases;
}
