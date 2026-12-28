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
const report = `# Scoring speed in Node

| Measure | Median | 99th percentile |
|---|---:|---:|
| Time per request (µs) | ${median(times).toFixed(2)} | ${p99(times).toFixed(2)} |
| Request length (Unicode code points) | ${median(lengths)} | ${p99(lengths)} |

Node ${process.version} on ${cpus()[0]?.model.trim() ?? process.arch}. The sample contains 10,000 held-out rows selected without replacement using seed 2026. Repeated texts are retained.

After 1,000 warm-up calls, one thread scored each canonical request once. A monotonic timer measured normalization, feature hashing, scoring and evidence selection together. The median averages the two middle values. The 99th percentile uses nearest rank.

These local wall times include timer overhead and possible scheduling pauses. They exclude file loading, log parsing, sorting and network calls. They cannot establish Worker CPU usage.
`;
writeFileSync(file("../../results/speed.md"), report);
