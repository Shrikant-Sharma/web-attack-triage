import { test } from "node:test";
import assert from "node:assert/strict";
import { batches } from "../src/run.ts";

test("score steps respect both the line cap and long input budget", () => {
  const rows = Array.from({ length: 200 }, (_, i) => ({line: i + 1, text: "get /"}));
  assert.deepEqual(batches(rows).map(block => block.length), [50, 50, 50, 50]);
  const long = rows.map(row => ({...row, text: "a".repeat(4000)}));
  const blocks = batches(long);
  assert.ok(blocks.every(block => block.length <= 4));
  assert.deepEqual(blocks.flat(), long);
});
