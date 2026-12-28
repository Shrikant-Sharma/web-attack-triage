import { readFileSync, writeFileSync } from "node:fs";
import { cpus } from "node:os";
import { createScorer } from "../src/score.ts";

const file = path => new URL(path, import.meta.url);
const weights = new Int8Array(readFileSync(file("../src/weights.bin")));
const model = JSON.parse(readFileSync(file("../src/model.json"), "utf8"));
const score = createScorer(weights, model);
const requests = JSON.parse(readFileSync(file("../../data/speed.json"), "utf8"));
if (requests.length !== 10_000 || !requests.every(text => typeof text === "string")) {
  throw new Error("Expected 10,000 canonical requests");
}

// Warm the scorer before starting any measurement.
for (let i = 0; i < 1_000; i++) score(requests[i]);
const times = requests.map(text => {
  const start = process.hrtime.bigint();
  const result = score(text);
  const elapsed = process.hrtime.bigint() - start;
  if (!Number.isFinite(result.margin) || !Array.isArray(result.spans)) {
    throw new Error("Incomplete score");
  }
  return Number(elapsed) / 1_000;
});

const lengths = requests.map(text => Array.from(text).length);
for (const values of [lengths, times]) values.sort((a, b) => a - b);
const median = values => (values[4999] + values[5000]) / 2;
const p99 = values => values[Math.ceil(values.length * 0.99) - 1];
const report = `# Scoring speed

| Measure | Median | 99th percentile | Longest |
|---|---:|---:|---:|
| Time for a request (µs) | ${median(times).toFixed(0)} | ${p99(times).toFixed(0)} | ${times.at(-1).toFixed(0)} |
| Characters in a request | ${median(lengths)} | ${p99(lengths)} | ${lengths.at(-1)} |

10,000 requests of websites that training never saw, drawn at random. Node ${process.version} on ${cpus()[0]?.model.trim() ?? process.arch}, one thread, after 1,000 calls to warm up. The time covers hashing, all windows, the score and the marked evidence. It leaves out reading the log line.

A Worker on the free plan has 10 ms of processor time for a step. A step scores at most 25 requests or 6,000 characters, because the first calls in a fresh Worker are several times slower than these. The clock inside a Worker stands still during a calculation, so this was measured in Node.
`;
writeFileSync(file("../../results/speed.md"), report);
