import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { readRequests, scoredText, splitLines } from "../src/read.ts";

test("1,000 made-up requests become the text that Python makes of them", () => {
  const cases = JSON.parse(readFileSync(new URL("./reading.json", import.meta.url), "utf8"));
  assert.equal(cases.length, 1000);
  for (const [target, headers, body, expected] of cases) assert.equal(scoredText(target, headers, body), expected);
});

test("a log line keeps its number, and an ordinary browser name is not read", () => {
  const log = '192.0.2.1 - - [18/Jul/2020:07:00:00 +0000] "GET /Shop%2520Here?q=A+B HTTP/1.1" 404 21 "-" "Example"';
  const rows = readRequests(log + "\r\nbad row\r\nHEAD /ok\r\n" + log.replace("Example", "() { :;}; echo"));
  assert.deepEqual(rows, [
    { line: 1, method: "GET", text: "/shop here?q=a b" },
    { line: 2, text: "bad row", unreadable: true },
    { line: 3, method: "HEAD", text: "/ok" },
    { line: 4, method: "GET", text: "/shop here?q=a b () { :;}; echo" }
  ]);
  assert.ok(readRequests(log + " extra")[0].unreadable);
});

test("combined logs preserve backslashes exactly as in Python", () => {
  const log = String.raw`192.0.2.1 - - [01/Jan/2026:00:00:00 +0000] "GET /a\\b HTTP/1.1" 200 5 "-" "x\\y"`;
  assert.equal(readRequests(log)[0].text, String.raw`/a\\b x\\y`);
  assert.equal(scoredText("/", [["Authorization", "'"]], ""), "/");
});

test("raw headers and a body belong to the request above them", () => {
  const lines = ["POST https://example.invalid?Key=%2541 HTTP/1.1", "Host: ignored", "DNT: 1",
    "Cookie: test=1; next='x", "User-Agent: Sample", "Authorization: Basic '", "", "A=%25C3%25A9+B", "GET /next HTTP/2"];
  assert.deepEqual(readRequests(lines.join("\n")), [
    { line: 1, method: "POST", text: "/?key=a a=é b next='x" },
    { line: 9, method: "GET", text: "/next" }
  ]);
  assert.equal(readRequests("GET /a%0d%0aSet-Cookie:x")[0].text, "/a␤set-cookie:x");
  assert.equal(readRequests("GET /%ff%2F%zz")[0].text, "/�/%zz");
  assert.equal(readRequests("GET /%252541")[0].text, "/%41");
});

test("unrecognized rows are never repaired", () => {
  const invalid = ["GET", "no method", "GET / HTTP/9.1", "GET /A B", "GET *", "GET http://"];
  assert.ok(readRequests(invalid.join("\n")).every(row => row.unreadable));
  assert.equal(readRequests("OPTIONS * HTTP/1.1")[0].text, "*");
});

test("line and character limits are enforced without cutting a line", () => {
  assert.equal(readRequests("GET /\n".repeat(200)).length, 200);
  assert.throws(() => splitLines("GET /\n".repeat(201)), /200/);
  assert.throws(() => readRequests("  "), /request/);
  const long = "GET /" + "🙂".repeat(3995);
  assert.equal(readRequests(long)[0].text, long.slice(4));
  assert.throws(() => readRequests("GET /\n" + long + "a"), /Line 2/);
  const rows = readRequests("POST /\n\n" + "a".repeat(4000) + "\nGET /");
  assert.ok(rows[0].unreadable);
  assert.equal(rows[1].line, 4);
});
