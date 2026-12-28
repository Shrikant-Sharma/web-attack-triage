import { test } from "node:test";
import assert from "node:assert/strict";
import { answer, csv } from "../src/chat.ts";

const run = {
  id: 9,
  rows: [
    {line:1, score:84, label:"clean", text:"private content"},
    {line:2, unreadable:true},
    {line:3, score:41, label:"likely attack"},
    {line:4, score:3, label:"attack"}
  ],
  explanations:[{line:4, kind:"scanning", meaning:"Repeated paths.", next:"Verify access."}],
  corrections:[
    {line:4, label:"likely clean", reason:'Trusted "test", verified'},
    {line:4, label:"clean", reason:"Approved by analyst"}
  ]
};

test("saved-run questions preserve original scores and use the latest correction", () => {
  const worst = answer(run, "Which was the riskiest?");
  assert.match(worst, /Line 4 scored 3 \(attack\)/);
  assert.match(worst, /Approved by analyst/);
  assert.match(answer(run, "Explain line #4"), /Repeated paths/);
  assert.match(answer(run, "Why line 3?"), /No explanation/);
  assert.match(answer(run, "Line 2"), /unreadable/);
  assert.match(answer(run, "Line 5"), /not in this run/);
  assert.doesNotMatch(answer(run, "Line 1"), /private content/);
  assert.match(answer(run, "Explain line 4 from run 8"), /only use this run/);
  assert.match(answer(run, "Why is the sky blue?"), /only use this run/);
  assert.equal(run.rows[0].line, 1);
});

test("class queries and corrections report separate saved facts", () => {
  assert.match(answer(run, "Which lines were flagged?"), /3, 4/);
  assert.match(answer(run, "How many likely attacks?"), /likely attack” — 1/);
  assert.match(answer(run, "Unreadable lines?"), /Lines 2/);
  assert.match(answer(run, "How many corrections?"), /2 across 1/);
  assert.match(answer(run, "Summary"), /3 requests scored/);
});

test("CSV preserves correction history and escapes spreadsheet operators", () => {
  assert.equal(csv(run).split("\r\n").length, 4);
  assert.match(csv(run), /"9","4","3","attack","likely clean","Trusted ""test"", verified"/);
  assert.doesNotMatch(csv(run), /private content/);
  for (const reason of [" =1", "+1", "-1", "\t@note", "\u200B＝1", "\n1"]) {
    const correction = {...run.corrections[0], reason};
    assert.ok(csv({...run, corrections:[correction]}).includes('"' + "'" + reason + '"'));
  }
});
