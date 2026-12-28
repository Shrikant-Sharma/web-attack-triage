import { WorkflowEntrypoint, type WorkflowEvent, type WorkflowStep } from "cloudflare:workers";
import { getAgentByName } from "agents";
import { AIChatAgent } from "@cloudflare/ai-chat";
import weights from "./weights.bin";
import model from "./model.json";
import { createScorer } from "./score";
import { readRequests, splitLines, type Parsed } from "./read";
import { answer, csv } from "./chat";
import { classes } from "./run";
import { batches, type Job, type Line, type Outcome, type Run, type Scored } from "./run";

import { fallback } from "./explain";
import { explain } from "./inference";

export { ExplanationQuota } from "./quota";
const KEEP_SECONDS = 30 * 24 * 60 * 60;  // the page says 30 days
const scoreRequest = createScorer(new Int8Array(weights), model);

export class ChatAgent extends AIChatAgent<Env> {
  static readonly scoreRequest = scoreRequest;
  maxPersistedMessages = 100;

  async onStart() {
    this.sql`CREATE TABLE IF NOT EXISTS runs (
      id INTEGER PRIMARY KEY, phase TEXT NOT NULL, outcome TEXT)`;
    this.sql`CREATE TABLE IF NOT EXISTS inputs (
      run INTEGER, seq INTEGER, content TEXT, PRIMARY KEY(run,seq))`;
    this.sql`CREATE TABLE IF NOT EXISTS findings (
      run INTEGER, line INTEGER, score INTEGER, result TEXT, PRIMARY KEY(run,line))`;
    this.sql`CREATE TABLE IF NOT EXISTS corrections (
      id INTEGER PRIMARY KEY, run INTEGER, line INTEGER, label TEXT, reason TEXT)`;
    this.sql`CREATE TABLE IF NOT EXISTS conversation (
      id INTEGER PRIMARY KEY, run INTEGER, question TEXT, answer TEXT)`;
  }

  async begin(input: string) {
    const [{id}] = this.sql<{id:number}>`INSERT INTO runs(phase) VALUES ('reading') RETURNING id`;
    await this.schedule(KEEP_SECONDS, "expire", id);
    // Input can exceed the Workflow event limit even with 200 valid Unicode lines.
    const lines = splitLines(input);
    for (let i = 0; i < lines.length; i += 25) {
      const content = lines.slice(i, i + 25).join("\n");
      this.sql`INSERT INTO inputs VALUES (${id}, ${i}, ${content})`;
    }
    return id;
  }

  // Each saved run removes itself, whether or not the visitor returns.
  async expire(run: number) {
    this.sql`DELETE FROM inputs WHERE run=${run}`;
    this.sql`DELETE FROM findings WHERE run=${run}`;
    this.sql`DELETE FROM corrections WHERE run=${run}`;
    this.sql`DELETE FROM conversation WHERE run=${run}`;
    this.sql`DELETE FROM runs WHERE id=${run}`;
  }

  async prepare(run: number) {
    const source = this.sql<{content:string}>`SELECT content FROM inputs
      WHERE run=${run} AND seq >= 0 ORDER BY seq`.map(r => r.content).join("\n");
    const blocks = batches(readRequests(source));
    blocks.forEach((rows, i) => {
      this.sql`INSERT OR REPLACE INTO inputs VALUES (${run}, ${-1-i}, ${JSON.stringify(rows)})`;
    });
    this.sql`UPDATE runs SET phase='scoring' WHERE id=${run} AND phase='reading'`;
    return blocks.length;
  }

  async block(run: number, seq: number): Promise<Parsed[]> {
    return JSON.parse(this.sql<{content:string}>`SELECT content FROM inputs
      WHERE run=${run} AND seq=${-1-seq}`[0].content);
  }

  async save(run: number, rows: Line[]) {
    for (const row of rows) {
      const rank = "score" in row ? row.score : 100;
      this.sql`INSERT OR IGNORE INTO findings VALUES
        (${run}, ${row.line}, ${rank}, ${JSON.stringify(row)})`;
    }
  }

  async worst(run: number): Promise<Scored[]> {
    const top = this.sql<{result:string}>`SELECT result FROM findings
      WHERE run=${run} AND score <= 80 ORDER BY score,line LIMIT 5`.map(r => JSON.parse(r.result));
    this.sql`UPDATE runs SET phase='explaining' WHERE id=${run} AND phase='scoring'`;
    return top;
  }

  async finish(run: number, outcome: Outcome, failed = false) {
    this.sql`UPDATE runs SET phase=${failed ? "failed" : "complete"}, outcome=${JSON.stringify(outcome)}
      WHERE id=${run} AND outcome IS NULL`;
    this.sql`DELETE FROM inputs WHERE run=${run}`;
  }

  async snapshot(requested: number): Promise<Run | null> {
    const record = this.sql<{id:number;phase:Run["phase"];outcome:string|null}>`
      SELECT * FROM runs WHERE id=${requested} OR ${requested}=0 ORDER BY id DESC LIMIT 1`[0];
    if (!record) return null;
    const {id, phase, outcome} = record;
    const rows = this.sql<{result:string}>`SELECT result FROM findings WHERE run=${id}
      ORDER BY score,line`.map(r => JSON.parse(r.result));
    const corrections = this.sql<Run["corrections"][number]>`
      SELECT line,label,reason FROM corrections WHERE run=${id} ORDER BY id`;
    const conversation = this.sql<Run["conversation"][number]>`
      SELECT question,answer FROM conversation WHERE run=${id} ORDER BY id`;
    const [ids] = this.sql<{oldest:number;latest:number}>`SELECT MIN(id) AS oldest, MAX(id) AS latest FROM runs`;
    return { id, phase, rows, ...ids, corrections, conversation, explanations: [], ...(outcome ? JSON.parse(outcome) : {}) };
  }

  async correct(run: number, line: number, label: string, reason: string) {
    const row = this.sql<{result:string}>`SELECT result FROM findings
      WHERE run=${run} AND line=${line} AND score < 100`[0];
    if (!row || !classes.includes(label) || label === JSON.parse(row.result).label) return false;
    // Append each correction without changing the model output or earlier feedback.
    this.sql`INSERT INTO corrections(run,line,label,reason) VALUES (${run},${line},${label},${reason})`;
    return true;
  }

  async ask(run: number, question: string) {
    const data = await this.snapshot(run);
    if (!data) return false;
    const reply = answer(data, question);
    this.sql`INSERT INTO conversation(run,question,answer) VALUES (${run},${question},${reply})`;
    return true;
  }
}

const session = (env: Env, owner: string) => getAgentByName<Env, ChatAgent>(env.ChatAgent, owner);

export class TriageWorkflow extends WorkflowEntrypoint<Env, Job> {
  async run(event: WorkflowEvent<Job>, step: WorkflowStep) {
    const {owner, run} = event.payload;
    const agent = await session(this.env, owner);
    try {
      const count = await step.do("read", () => agent.prepare(run));
      for (let seq = 0; seq < count; seq++) {
        const rows = await step.do("score " + seq, async () => {
          const block = await agent.block(run, seq);
          return block.map((row): Line => {
            if (row.unreadable) return {...row, unreadable: true};
            const {score, label, spans} = scoreRequest(row.text);
            return {...row, score, label, spans};
          });
        });
        // Publish each batch before inference. Replaying a save cannot duplicate a line.
        await step.do("save " + seq, () => agent.save(run, rows));
      }
      const top = await step.do("worst", () => agent.worst(run));
      let outcome: Outcome = {explanations: []};
      if (top.length) {
        outcome = await step.do("explain", {retries: {limit: 0, delay: "1 second"}, timeout: "45 seconds"},
          () => explain(this.env, owner, event.instanceId, top))
          .catch(() => fallback(top));
      }
      await step.do("save explanations", () => agent.finish(run, outcome));
      return {run};
    } catch {
      await agent.finish(run, {explanations: [], note: "The run stopped early. Saved scores are still available."}, true);
      throw new Error("Triage stopped");
    }
  }
}

function json(data: unknown, status = 200, owner?: string) {
  const headers = new Headers({"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"});
  if (owner) headers.set("Set-Cookie", "triage=" + owner + "; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=" + KEEP_SECONDS);
  return Response.json(data, {status, headers});
}

export default {
  async fetch(request: Request, env: Env) {
    const url = new URL(request.url);
    const path = /^\/api\/run(?:\/([1-9]\d{0,8})(?:\/(correct|ask|corrections\.csv))?)?$/.exec(url.pathname);
    if (!path) return json({error:"Not found"}, 404);
    const origin = request.headers.get("Origin");
    if (origin && origin !== url.origin) return json({error:"Same origin required"}, 403);
    const existing = request.headers.get("Cookie")?.match(/(?:^|;\s*)triage=([0-9a-f-]{36})(?:;|$)/)?.[1];
    const id = Number(path[1] ?? 0);
    const action = path[2];
    // Looking at the page stores nothing. A visitor's first run creates the cookie and the storage.
    if (!existing && (id || request.method === "GET")) {
      return action ? json({error:"No saved run."}, 404) : json(null);
    }
    const owner = existing ?? crypto.randomUUID();
    if (request.method === "GET" && !action) return json(await (await session(env, owner)).snapshot(id));
    if (request.method === "GET" && action === "corrections.csv") {
      const run = await (await session(env, owner)).snapshot(id);
      if (!run) return json({error:"No saved run."}, 404);
      return new Response(csv(run), {headers: {
        "Content-Type":"text/csv; charset=utf-8", "Cache-Control":"no-store",
        "Content-Disposition":"attachment; filename=corrections-" + id + ".csv",
        "X-Content-Type-Options":"nosniff"
      }});
    }
    if (request.method !== "POST" || (id && !action)) return json({error:"Unsupported request"}, 405);
    if (request.headers.get("Content-Type")?.split(";")[0] !== "application/json") return json({error:"JSON required"}, 415);
    if (Number(request.headers.get("Content-Length")) > 5000000) return json({error:"Input too large"}, 413);
    const body = await request.json<Record<string,unknown>>().catch(() => null);
    if (action === "correct") {
      const agent = await session(env, owner);
      const {line, label, reason} = body ?? {};
      if (typeof line !== "number" || !Number.isInteger(line) || typeof label !== "string" ||
          typeof reason !== "string" || !reason.trim() || reason.length > 500 ||
          !await agent.correct(id, line, label, reason.trim())) {
        return json({error:"Choose a different class and enter a reason."}, 400);
      }
      return json(await agent.snapshot(id));
    }
    if (action === "ask") {
      const agent = await session(env, owner);
      const question = body?.question;
      if (typeof question !== "string" || !question.trim() || question.length > 500 ||
          !await agent.ask(id, question.trim())) {
        return json({error:"Enter a question about this saved run."}, 400);
      }
      return json(await agent.snapshot(id));
    }
    if (action) return json({error:"Unsupported request"}, 405);
    if (typeof body?.input !== "string" || !body.input.trim()) return json({error:"Paste some log lines first."}, 400);
    try { splitLines(body.input); } catch {
      return json({error:"Use at most 200 lines and 4,000 characters per line."}, 400);
    }
    const agent = await session(env, owner);
    const run = await agent.begin(body.input);
    try {
      await env.TRIAGE.create({params: {owner, run}});
    } catch {
      await agent.finish(run, {explanations: [], note:"Could not start the run."}, true);
      return json({error:"Could not start the run."}, 503);
    }
    // Each run renews the cookie, so that it lasts as long as the newest run.
    return json({id:run}, 202, owner);
  }
} satisfies ExportedHandler<Env>;
