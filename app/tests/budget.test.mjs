import { test } from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { exhaust, fingerprint, forget, forgetAt, initialize, reserve } from "../src/budget.ts";

function fresh(t) {
  const db = new DatabaseSync(":memory:");
  t.after(() => db.close());
  const sql = { exec(query, ...params) {
    const result = db.prepare(query).all(...params);
    return { toArray: () => result };
  }};
  initialize(sql);
  return sql;
}

const midnight = Date.UTC(2026, 11, 28);

test("daily budget is shared, rounds up, and a replay cannot reserve twice", t => {
  const sql = fresh(t);
  assert.ok(reserve(sql, "a", 7998.1, "first", midnight - 1));
  initialize(sql);
  assert.equal(reserve(sql, "a", 1, "first", midnight - 1), false);
  assert.equal(reserve(sql, "b", 2, "second", midnight - 1), false);
  assert.ok(reserve(sql, "b", 1, "second", midnight - 1));
  assert.equal(reserve(sql, "c", 1, "third", midnight - 1), false);
  assert.equal(reserve(sql, "a", 1, "first", midnight), false);
  assert.ok(reserve(sql, "c", 8000, "third", midnight));
});

test("visitor limit rolls over an hour including across midnight", t => {
  const sql = fresh(t);
  for (let i = 0; i < 10; i++) assert.ok(reserve(sql, "a", 130, String(i), midnight - 1));
  assert.equal(reserve(sql, "a", 130, "new", midnight), false);
  assert.ok(reserve(sql, "b", 130, "other", midnight));
  assert.equal(reserve(sql, "a", 130, "new", midnight + 3_599_998), false);
  assert.ok(reserve(sql, "a", 130, "new", midnight + 3_599_999));
});

test("provider exhaustion stops everyone only until midnight UTC", t => {
  const sql = fresh(t);
  exhaust(sql, midnight - 2);
  exhaust(sql, midnight - 1);
  assert.equal(reserve(sql, "a", 1, "a", midnight - 1), false);
  assert.equal(reserve(sql, "b", 1, "b", midnight - 1), false);
  assert.ok(reserve(sql, "a", 1, "a", midnight));
});

test("a day later nothing of a visitor is left", t => {
  const sql = fresh(t);
  const kept = () => sql.exec("SELECT id FROM reservations ORDER BY at_ms").toArray().map(row => row.id);
  const hour = 3_600_000;
  assert.ok(reserve(sql, "a", 1, "evening", midnight - 2 * hour));
  assert.ok(reserve(sql, "a", 1, "late", midnight - hour / 2));
  // The last hour still counts for the visitor, so it outlives midnight.
  assert.ok(reserve(sql, "b", 1, "morning", midnight));
  assert.deepEqual(kept(), ["run:late", "run:morning"]);
  assert.equal(forgetAt(midnight - 1), midnight + hour);
  assert.equal(forgetAt(midnight), midnight + 25 * hour);
  forget(sql, forgetAt(midnight));
  assert.deepEqual(kept(), []);
});

test("the counter never sees the cookie", async () => {
  assert.equal(await fingerprint("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  assert.notEqual(await fingerprint("a"), await fingerprint("b"));
});

test("invalid reservations fail closed", t => {
  const sql = fresh(t);
  for (const cost of [0, -1, NaN, Infinity, 8001]) {
    assert.equal(reserve(sql, "visitor", cost, "run", midnight), false);
  }
  assert.ok(reserve(sql, "visitor", 8000, "run", midnight));
});
