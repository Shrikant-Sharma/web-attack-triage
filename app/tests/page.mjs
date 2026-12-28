import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {chromium} from "playwright-core";
import {createServer} from "vite";

// A disposable browser profile and local bindings keep this test off Workers AI.
const dev = await createServer({mode:"test", logLevel:"error", server:{host:"127.0.0.1",port:5194}});
let browser;
try {
  await dev.listen();
  const url = dev.resolvedUrls.local[0];
  browser = await chromium.launch({channel:process.env.TEST_BROWSER || "msedge", headless:true});
  const page = await browser.newPage({viewport:{width:1360,height:890}, colorScheme:"light"});
  const errors = [];
  page.on("pageerror", e=>errors.push(e.name));
  page.setDefaultTimeout(18000);
  const shot = async name => {
    if (process.env.SHOW_TEST_PAGE) await page.screenshot({path:"../data/"+name+".png",fullPage:name!=="triage-mobile"});
  };
  const button = (name) => page.getByRole("button",{name,exact:true});
  await page.goto(url);
  const editor = page.getByRole("textbox",{name:"Request logs"});
  await editor.waitFor();
  await shot("triage-empty");
  await button("Try an example").click();
  assert.equal((await editor.inputValue()).split("\n").length,10);
  await button("Analyze requests").click();
  await page.locator(".chat").waitFor();
  const rows = page.locator("tbody tr");
  assert.equal(await rows.count(),10);
  const scores = (await page.locator(".number").allTextContents()).map(Number);
  assert.deepEqual(scores,[...scores].sort((a,b)=>a-b));
  const eligible = scores.filter(score => score <= 80);
  assert.ok(eligible.length > 0 && eligible.length < scores.length);
  assert.equal(await page.locator(".details article").count(), Math.min(5, eligible.length));
  assert.equal(await page.locator("tr.level-3 mark").count(), 0);
  assert.ok(await page.locator("mark").count());
  await shot("triage-results");
  await editor.fill("GET /search?q=<script> HTTP/1.1\nnot a log\nGET /.git/ HTTP/1.1");
  await button("Analyze requests").click();
  await page.getByRole("heading",{name:"Run 2",exact:true}).waitFor();
  await page.locator(".chat").waitFor();
  const line = page.locator("tr[data-line='1']");
  assert.equal(await line.locator("code").textContent(),"GET /search?q=<script>");
  assert.equal(await page.locator("main script").count(),0);
  assert.equal(await page.locator("tr[data-line='2'] .badge").innerText(),"Unreadable");
  const original = await line.locator(".number").textContent();
  await button("Wrong? Line 1").click();
  await page.getByLabel("Correct class").selectOption("likely attack");
  await page.getByLabel("Reason").fill("=Review the marked fragment");
  await button("Save correction").click();
  await line.locator(".correction").waitFor();
  assert.equal(await line.locator(".number").textContent(),original);
  const chat = page.getByLabel("Question about this run");
  await chat.fill("Why was line 1 marked?");
  await button("Ask").click();
  await page.locator(".turn").waitFor();
  assert.ok((await page.locator(".turn").textContent()).includes("latest correction"));
  const download = page.waitForEvent("download");
  await page.getByRole("link",{name:"Download corrections"}).click();
  const csv = await readFile(await (await download).path(),"utf8");
  assert.ok(csv.includes(`"2","1","${original}",`));
  assert.ok(csv.includes("'=Review the marked fragment"));
  await page.reload();
  await line.locator(".correction").waitFor();
  assert.equal(await page.locator(".turn").count(),1);
  await button("Previous run").click();
  await page.getByRole("heading",{name:"Run 1",exact:true}).waitFor();
  assert.equal(await page.locator(".turn").count(),0);
  assert.equal(await page.locator(".correction").count(),0);
  await page.setViewportSize({width:390,height:844});
  await button("Use dark mode").click();
  await button("Use light mode").waitFor();
  await page.locator(".results").evaluate(section=>section.scrollIntoView());
  await shot("triage-mobile");
  for (const width of [390,320,768,1024]) {
    await page.setViewportSize({width,height:800});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),"overflow at "+width);
  }
  assert.deepEqual(errors,[]);
  console.log("Page passed. Example, sorted table, inert tag, corrections, CSV, saved chat, run isolation, mobile and dark mode.");
} finally {
  await browser?.close();
  await dev.close();
}
