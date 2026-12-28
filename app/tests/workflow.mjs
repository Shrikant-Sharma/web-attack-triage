import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { resolve } from "node:path";
import { setTimeout as pause } from "node:timers/promises";
import { Miniflare, convertV4MiniflareOptions } from "miniflare";

const root = resolve("dist/web_attack_triage");
const files = ["index.js", ...readdirSync(root + "/assets").map(a => "assets/" + a)];
const mf = new Miniflare(convertV4MiniflareOptions({
  modulesRoot: root, compatibilityDate: "2026-06-11", compatibilityFlags: ["nodejs_compat"],
  modules: files.map(f => ({type: f.endsWith(".bin") ? "Data" : "ESModule", path: root + "/" + f})),
  durableObjects: {ChatAgent: {className: "ChatAgent", useSQLite:true},
    QUOTA:{className:"ExplanationQuota",useSQLite:true}},
  workflows: {TRIAGE: {name: "web-attack-triage-run", className:"TriageWorkflow"}}
}));

let cookie = "";
async function api(path = "", body, useCookie = true) {
  const response = await mf.dispatchFetch("https://triage.test/api/run" + path, {
    method: body ? "POST" : "GET",
    headers: {"Content-Type":"application/json", Cookie:useCookie ? cookie : ""},
    body: body ? JSON.stringify(body) : undefined
  });
  if (response.headers.has("set-cookie")) {
    assert.ok(body?.input, "Only a first run may create a cookie");
    if (useCookie) cookie = response.headers.get("set-cookie").split(";")[0];
  }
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
  assert.equal(cookie, "", "Looking at the page and a refused input store nothing");
  const run = await analyze(["bad row", ...Array.from({length:199}, (_,i) => "GET /item/" + i)].join("\n"));
  assert.equal(run.rows.length, 200);
  assert.equal(new Set(run.rows.map(row => row.line)).size, 200);
  assert.equal(run.rows.at(-1).unreadable, true);
  assert.equal(run.rows.at(-1).line, 1);
  for (let i = 1; i < 199; i++) assert.ok(run.rows[i - 1].score <= run.rows[i].score);
  assert.equal(await api("/" + run.id, undefined, false), null);
  const clean = await analyze("GET /about");
  assert.equal(clean.explanations.length, 0);
  const flagged = await analyze(["GET /.git/", "GET /about", "GET /login", "GET /", "GET /docs", "GET /cart"].join("\n"));
  // Only what is not clean is explained, the worst first.
  const open = flagged.rows.filter(row => row.score <= 80).slice(0, 5);
  assert.ok(open.length);
  assert.deepEqual(flagged.explanations.map(x => x.line), open.map(x => x.line));
  assert.ok(flagged.note.includes("offline"));
  assert.ok(flagged.rows[0].score <= 20);
  const line = flagged.rows[0].line;
  const first = {line, label:"likely attack", reason:"Initial assessment"};
  const second = {line, label:"likely clean", reason:"Reviewed again"};
  const route = "/" + flagged.id;
  assert.ok((await api(route + "/correct", first, false)).error);
  assert.ok((await api(route + "/correct", {...first, reason:"   "})).error);
  assert.ok((await api(route + "/correct", {...first, label:flagged.rows[0].label})).error);
  await api(route + "/correct", first);
  await api(route + "/correct", second);
  await api(route + "/ask", {question:"Why line " + line + "?"});
  const reviewed = await api(route);
  assert.deepEqual(reviewed.rows, flagged.rows);
  assert.deepEqual(reviewed.corrections, [first, second]);
  assert.match(reviewed.conversation[0].answer, /Reviewed again/);
  assert.equal(await api(route, undefined, false), null);
  const next = await analyze("not a request");
  assert.ok((await api("/" + next.id + "/correct", {...first, line:1})).error);
  assert.equal(next.corrections.length, 0);
  assert.equal(next.conversation.length, 0);
  assert.notEqual(run.id, next.id);
  assert.equal(next.explanations.length, 0);
  assert.equal((await api("/" + run.id)).rows.length, 200);
  const agents = await mf.getDurableObjectNamespace("ChatAgent");
  const agent = agents.get(agents.idFromName(cookie.split("=")[1]));
  await agent.expire(run.id);
  assert.equal(await api("/" + run.id), null);
  assert.equal((await api("/" + next.id)).oldest, clean.id);
  assert.equal((await api("/" + flagged.id)).corrections.length, 2);
  console.log("Workflow passed. 200 unique line numbers, sorted results, unreadable input, correction history, chat, saved runs, visitor isolation and expiry.");
} finally {
  await mf.dispose();
}
