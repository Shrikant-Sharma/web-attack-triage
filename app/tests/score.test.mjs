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
const SIZE = 2 ** 19;
const index = text => Math.abs(murmur(encode(text))) % SIZE;

function checkSpans(text, spans) {
  assert.ok(spans.length <= 3);
  let last = Infinity;
  for (const [i, span] of spans.entries()) {
    assert.ok(span.start >= 0 && span.end <= text.length && span.end > span.start);
    assert.equal(text.slice(span.start, span.end), span.text);
    assert.ok(span.weight > 0 && span.weight <= last);
    last = span.weight;
    for (const other of spans.slice(0, i)) assert.ok(span.end <= other.start || span.start >= other.end);
  }
}

function compare(texts, expected) {
  let largest = 0;
  for (const [i, text] of texts.entries()) {
    const [margin, shown, count] = expected[i];
    const result = score(text);
    largest = Math.max(largest, Math.abs(result.margin - margin));
    assert.ok(Math.abs(result.margin - margin) <= 1e-6, "Margin of case " + i);
    assert.equal(result.score, shown, "Score of case " + i);
    assert.equal(result.count, count, "Pieces of case " + i);
    assert.equal(result.label, classOf(shown));
    checkSpans(text, result.spans);
  }
  return largest;
}

test("MurmurHash3 gives the signed values that scikit-learn uses", () => {
  assert.equal(weights.byteLength, SIZE);
  assert.equal(murmur(encode("foo")), -156908512);
  assert.equal(murmur(encode("hello")), 613153351);
});

test("each different piece counts once in a window", () => {
  assert.equal(score("").margin, model.intercept);
  assert.equal(score("é").count, 0);
  assert.equal(score("é🙂").count, 1);
  assert.equal(score("aaaaaaaaaaaaaaaa").count, 3);
  const w = new Int8Array(SIZE);
  w[index("ab")] = 10;
  const custom = createScorer(w, { ...model, scale: 1, intercept: 0 });
  assert.ok(Math.abs(custom("abab").margin - 10 / Math.sqrt(5 + model.calm)) < 1e-12);
});

test("the worst window decides, wherever it stands", () => {
  const w = new Int8Array(SIZE);
  w[index("🙂<s")] = 40;
  const custom = createScorer(w, { ...model, scale: 1, intercept: -1 });
  const plain = "/é🙂/shop/item".repeat(40);
  assert.equal(custom(plain).margin, -1);
  assert.deepEqual(custom(plain).spans, []);
  for (const cut of [0, 15, 280, plain.length]) {
    const text = plain.slice(0, cut) + "🙂<s" + plain.slice(cut);
    const result = custom(text);
    assert.ok(result.margin > 0, "Cut " + cut);
    assert.equal(result.spans.length, 1);
    assert.equal(result.spans[0].start, cut);
    assert.ok(result.spans[0].text.startsWith("🙂<s"));
  }
});

test("a mark ends at a word's edge, and a clean request has none", () => {
  const w = new Int8Array(SIZE);
  w[index("' o")] = 90;
  w[index("=1")] = w[index("&c")] = -99;
  w[index("ab")] = 90;
  w[index("zz")] = 5;
  const custom = createScorer(w, { ...model, scale: 1, intercept: 0 });
  const marks = custom("/x?id=7' or 1=1&b=cabs&c=zz").spans.map(s => s.text);
  assert.deepEqual(marks.sort(), ["' or", "cabs"]);
  assert.deepEqual(createScorer(w, { ...model, scale: 1, intercept: -99 })("/x' or").spans, []);
});

test("a word crossing either window edge is marked in full", () => {
  const w = new Int8Array(SIZE);
  w[index("ab")] = 100;
  const custom = createScorer(w, { ...model, scale:1, intercept:0 });
  for (const text of ["ab" + "x".repeat(95), "x".repeat(95) + "ab"]) {
    assert.deepEqual(custom(text).spans.map(s => s.text), [text]);
  }
});

test("ties stay on the less suspicious side of each class boundary", () => {
  for (const [value, label] of [[20, "attack"], [21, "likely attack"], [50, "likely attack"],
    [51, "likely clean"], [80, "likely clean"], [81, "clean"]]) assert.equal(classOf(value), label);
  for (const [i, edge] of [20, 50, 80].entries()) {
    assert.equal(displayScore(model.cuts[i], model.cuts), edge + 1);
    assert.equal(displayScore(model.cuts[i] + 1e-8, model.cuts), edge);
  }
  assert.equal(displayScore(1, [1, 1, 1]), 81);
});

test("1,000 made-up texts get the numbers that Python saved", () => {
  // The same rule as constructed() in model/export.py.
  const pieces = ["a", "/a", "a b", "é", "ς", "🙂", "i̇", "a0/", "ß", "<b>", "../", "' or 1=1"];
  const texts = Array.from({ length: 1000 }, (_, i) => pieces[i % 12].repeat(i % 40 + 1) + i + "/" + i * 7919);
  compare(texts, read("./reference.json"));
});

const local = existsSync(file("../../data/parity.json"));
test("1,000 held-out requests get the same numbers in Python and TypeScript",
  { skip: local ? false : "Run model/export.py first" }, () => {
  const texts = read("../../data/speed.json").slice(0, 1000);
  const largest = compare(texts, read("../../data/parity.json"));
  if (process.env.WRITE_PARITY === "1") writeFileSync(file("../../results/parity.md"), [
    "# Python and TypeScript give the same scores", "",
    "Training and evaluation run in Python with scikit-learn. The Worker scores in TypeScript. "
    + "1,000 requests of websites that training never saw were scored in both.", "",
    "| Compared | Result |", "|---|---:|",
    "| Same score from 1 to 99 | 1,000 / 1,000 |",
    "| Same number of pieces in the worst window | 1,000 / 1,000 |",
    "| Largest difference of a margin | " + largest.toExponential(1) + " |", "",
    "1,000 made-up texts and 1,000 made-up raw requests (`app/tests/reference.json`, `app/tests/reading.json`) "
    + "check the same without the downloaded data.", ""
  ].join("\n"));
});
