import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { classOf, createScorer, displayScore, murmur } from "../src/score.ts";

const file = path => new URL(path, import.meta.url);
const read = path => JSON.parse(readFileSync(file(path), "utf8"));
const model = read("../src/model.json");
const weights = new Int8Array(readFileSync(file("../src/weights.bin")));
const score = createScorer(weights, model);
const encode = text => new TextEncoder().encode(text);
const index = text => Math.abs(murmur(encode(text))) % (2 ** 18);

function check(result, margin, expected, count, i) {
  const error = Math.abs(result.margin - margin);
  assert.ok(error <= 1e-6, "Margin mismatch on case " + i);
  assert.equal(result.count, count, "Feature count on case " + i);
  assert.equal(result.score, expected, "Display score on case " + i);
  assert.equal(result.label, classOf(expected));
  return error;
}

function checkSpans(text, spans) {
  assert.ok(spans.length <= 3);
  let last = Infinity;
  for (const [i, span] of spans.entries()) {
    assert.ok(span.start >= 0 && span.end <= text.length && span.end > span.start);
    assert.ok(text.slice(span.start, span.end) === span.text);
    assert.ok(span.contribution > 0 && span.contribution <= last);
    last = span.contribution;
    for (const other of spans.slice(0, i)) {
      assert.ok(span.end <= other.start || span.start >= other.end);
    }
  }
}

test("signed MurmurHash3 and binary feature counts", () => {
  assert.equal(weights.byteLength, 262144);
  assert.equal(murmur(encode("foo")), -156908512);
  assert.equal(murmur(encode("hello")), 613153351);
  assert.equal(score("").margin, model.intercept);
  assert.equal(score("é🙂").count, 0);
  assert.equal(score("aaaaaaaaaaaaaaaa").count, 3);
  assert.equal(score("a  \t\nb").margin, score("a b").margin);
  assert.equal(score("A\tB").count, 1);
  assert.equal(score("A\tB").margin, weights[index("a\tb")] * model.scale + model.intercept);
  const found = new Map();
  for (let i = 100; i < 10000; i++) {
    const key = index(String(i));
    if (found.has(key)) {
      const text = found.get(key) + " " + i;
      const expected = new Set();
      for (let n = 3; n <= 5; n++)
        for (let j = 0; j + n <= text.length; j++) expected.add(index(text.slice(j, j + n)));
      assert.equal(score(text).count, expected.size);
      return;
    }
    found.set(key, String(i));
  }
  assert.fail("Expected a collision in the deterministic test set");
});

test("ties stay on the less suspicious side of each class boundary", () => {
  for (const [value, label] of [[20, "attack"], [21, "likely attack"], [50, "likely attack"],
    [51, "likely clean"], [80, "likely clean"], [81, "clean"]]) assert.equal(classOf(value), label);
  for (const [i, edge] of [[0, 20], [2, 50], [3, 80]]) {
    assert.equal(displayScore(model.cuts[i], model.cuts), edge + 1);
    assert.equal(displayScore(model.cuts[i] + 1e-8, model.cuts), edge);
  }
  assert.equal(displayScore(1, [1, 1, 1, 1]), 81);
});

test("evidence follows the input through Unicode expansion and collapsed whitespace", () => {
  const w = new Int8Array(262144);
  w[index("a b")] = 10;
  w[index("🙂xy")] = 8;
  w[index("i\u0307z")] = 6;
  w[index("xy/")] = 5;
  const custom = createScorer(w, { ...model, scale: 1, intercept: 0 });
  const input = "İZ/A \t B/🙂XY/A  B";
  const {spans, count, margin} = custom(input);
  checkSpans(input, spans);
  assert.deepEqual(spans.map(s => s.text), ["A \t B", "🙂XY", "İZ"]);
  assert.equal(spans[0].start, 3);
  assert.ok(Math.abs(spans[0].contribution - 10 / Math.sqrt(count)) < 1e-12);
  assert.ok(Math.abs(margin - 29 / Math.sqrt(count)) < 1e-12);
  assert.deepEqual(custom("aa").spans, []);
});

test("1,000 constructed inputs match saved Python expectations without private data", () => {
  const fragments = ["a", "/a", "a\tb", "A  B", "é", "Σ", "🙂", "İ", "\n\t ", "a0/", "\u0085", "ß"];
  const rows = read("./reference.json");
  assert.equal(rows.length, 1000);
  rows.forEach(([margin, expected, count], i) => {
    const text = fragments[i % fragments.length].repeat(i % 7 + 1) + i + "/" + i * 7919;
    const result = score(text);
    check(result, margin, expected, count, i);
    checkSpans(text, result.spans);
  });
});

const hasPrivate = existsSync(file("../../data/parity.json"));
test("1,000 saved held-out requests match Python at both precisions",
  {skip: hasPrivate ? false : "Run model/export.py to generate local inputs"}, () => {
  const sample = read("../../data/speed.json").slice(0, 1000);
  const reference = read("../../data/parity.json");
  const fullBytes = readFileSync(file("../../data/full.f64"));
  const full = createScorer(new Float64Array(fullBytes.buffer, fullBytes.byteOffset, 262144),
                            {...model, scale: 1});
  assert.equal(sample.length, 1000);
  assert.equal(reference.length, 1000);
  let maxInt = 0, maxFull = 0, drift = 0, classes = 0, scores = 0, three = 0;
  for (const [i, text] of sample.entries()) {
    const [margin, expected, count, original, shown] = reference[i];
    const result = score(text);
    maxInt = Math.max(maxInt, check(result, margin, expected, count, i));
    maxFull = Math.max(maxFull, check(full(text), original, shown, count, i));
    drift = Math.max(drift, Math.abs(original - margin));
    scores += Number(expected !== shown);
    classes += Number(classOf(expected) !== classOf(shown));
    three += Number(result.spans.length === 3);
    checkSpans(text, result.spans);
  }
  const {total, flags} = read("../../data/rounding.json");
  assert.ok(flags[0] <= Math.floor(total / 1000) && flags[2] <= Math.floor(total / 100));
  const report = [
    "# Python and TypeScript scoring", "",
    "The first 1,000 of the 10,000 held-out requests drawn without replacement using seed 2026 were scored in both languages. Python used scikit-learn. The tolerance is 0.000001 on the raw decision margin. Repeated text remains in the sample.", "",
    "| Weights | Maximum absolute margin difference | Identical scores and classes |",
    "|---|---:|---:|",
    "| Signed 8-bit | " + maxInt.toExponential(4) + " | 1,000 / 1,000 |",
    "| Original floating point | " + maxFull.toExponential(4) + " | 1,000 / 1,000 |", "",
    "## Effect of rounding", "",
    "The Worker uses " + weights.byteLength.toLocaleString("en-US") + " signed bytes and one scale factor. Holding the validation thresholds fixed, rounding changed " + scores + " displayed scores and " + classes + " classes in this sample. The largest absolute change to a raw margin was " + drift.toFixed(6) + ". The original model evaluation uses floating-point weights.", "",
    "After rounding, the attack cutoff flagged " + flags[0] + " of " + total.toLocaleString("en-US") + " validation normals. The attack and likely attack classes together flagged " + flags[2] + ". The stricter evaluation cutoff flagged " + flags[1] + ". These counts cannot establish a production error rate.", "",
    "## Evidence", "",
    "Three disjoint positive spans were available on " + three.toLocaleString("en-US") + " of 1,000 requests. Each distinct feature contributes once at its first occurrence. The scorer chooses the largest remaining positive contribution that does not overlap a previously selected span. Ties favor the earliest position, then the shorter feature. With less evidence it returns fewer spans. Positions are zero-based UTF-16 offsets into the supplied text, with an exclusive end. Collisions make these local contributions approximate explanations.", ""
  ].join("\n");
  if (process.env.WRITE_PARITY === "1") writeFileSync(file("../../results/parity.md"), report);
});
