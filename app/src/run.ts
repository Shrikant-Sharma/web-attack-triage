import type { createScorer } from "./score";
import type { Parsed } from "./read";

export type Scored = Parsed & Pick<ReturnType<ReturnType<typeof createScorer>>, "score" | "label" | "spans">;
export type Line = Scored | (Parsed & { unreadable: true });
export type Explanation = { line: number; kind: string; meaning: string; next: string };
export type Outcome = { explanations: Explanation[]; note?: string };
export const classes = ["attack","likely attack","likely clean","clean"];
export type Correction = {line:number; label:string; reason:string};
export type Run = Outcome & {
  oldest: number;
  latest: number;
  corrections: Correction[];
  conversation: {question:string; answer:string}[];
  id: number;
  phase: "reading" | "scoring" | "explaining" | "complete" | "failed";
  rows: Line[];
};
export type Job = { owner: string; run: number };

export function batches(rows: Parsed[]) {
  const groups: Parsed[][] = [];
  let size = 0;
  for (const row of rows) {
    // A Free step has 10 ms of processor time, and the first calls in a fresh Worker are the slow ones.
    if (!groups.length || groups.at(-1)!.length >= 25 || size + row.text.length > 6000) {
      groups.push([]);
      size = 0;
    }
    groups.at(-1)!.push(row);
    size += row.text.length;
  }
  return groups;
}
