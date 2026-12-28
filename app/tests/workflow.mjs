import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { resolve } from "node:path";
import { setTimeout as pause } from "node:timers/promises";
import { Miniflare } from "miniflare";

const root = resolve("dist/web_attack_triage");
const files = ["index.js", ...readdirSync(root + "/assets").map(a => "assets/" + a)];
const mf = new Miniflare({
  modulesRoot: root, compatibilityDate: "2026-06-11", compatibilityFlags: ["nodejs_compat"],
  modules: files.map(f => ({type: f.endsWith(".bin") ? "Data" : "ESModule", path: root + "/" + f})),
  durableObjects: {ChatAgent: {className: "ChatAgent", useSQLite:true}},
  workflows: {TRIAGE: {name: "web-attack-triage-run", className:"TriageWorkflow"}}
});

let cookie = "";
async function api(path = "", body, useCookie = true) {
  const response = await mf.dispatchFetch("https://triage.test/api/run" + path, {
    method: body ? "POST" : "GET",
    headers: {"Content-Type":"application/json", Cookie:useCookie ? cookie : ""},
    body: body ? JSON.stringify(body) : undefined
  });
  if (useCookie && response.headers.has("set-cookie")) cookie = response.headers.get("set-cookie").split(";")[0];
  if (response.status >= 500) throw Error("Local Worker error " + response.status);
  return response.json();
}

async function analyze(input) {
  const {id} = await api("", {input});
  assert.ok(id);
  for (let n = 0; n < 250; n++) {
    const run = await api("/" + id);
    if (run.phase === "complete") return run;
    assert.notEqual(run.phase, "failed");
    await pause(80);
  }
  throw Error("Workflow did not finish");
}

try {
  assert.equal(await api(), null);
  assert.ok((await api("", {input:"GET /\n".repeat(201)})).error);
  const run = await analyze(["bad row", ...Array.from({length:199}, (_,i) => "GET /item/" + i)].join("\n"));
  assert.equal(run.rows.length, 200);
  assert.equal(new Set(run.rows.map(row => row.line)).size, 200);
  assert.equal(run.rows.at(-1).unreadable, true);
  assert.equal(run.rows.at(-1).line, 1);
  for (let i = 1; i < 199; i++) assert.ok(run.rows[i - 1].score <= run.rows[i].score);
  assert.equal(await api("/" + run.id, undefined, false), null);
  const next = await analyze("not a request");
  assert.notEqual(run.id, next.id);
  assert.equal(next.explanations.length, 0);
  assert.equal((await api("/" + run.id)).rows.length, 200);
  console.log("Workflow passed. 200 unique line numbers, sorted results, unreadable input, saved runs and visitor isolation.");
} finally {
  await mf.dispose();
}
