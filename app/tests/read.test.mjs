import assert from "node:assert/strict";
import { test } from "node:test";
import { readRequests, splitLines } from "../src/read.ts";

test("combined log input retains request fields only and preserves line numbers", () => {
  const log = '192.0.2.1 - - [18/Jul/2020:07:00:00 +0000] "GET /Shop%2520Here?q=A+B HTTP/1.1" 404 21 "-" "Example"';
  const rows = readRequests(log + "\r\nbad row\r\nHEAD /ok\r\n");
  assert.deepEqual(rows, [
    { line: 1, text: "get /shop here?q=a+b\nuser-agent: example" },
    { line: 2, text: "bad row", unreadable: true },
    { line: 3, text: "head /ok" }
  ]);
  assert.ok(readRequests(log + " extra")[0].unreadable);
});

test("raw request headers, body, and absolute URL match training normalization", () => {
  const headers = ["POST https://example.invalid?Key=%2541 HTTP/1.1", "Host: ignored",
    "DNT: 1.0", "ACCEPT: Text", "Cookie: test=1", "User-Agent: Sample", "Authorization: ignored",
    "", "A=%25C3%25A9+B", "GET /next HTTP/2"];
  assert.deepEqual(readRequests(headers.join("\n")), [
    { line: 1, text: "post /?key=a\nuser-agent: sample\ncookie: test=1\naccept: text\ndnt: 1\n\na=é+b" },
    { line: 10, text: "get /next" }
  ]);
  assert.equal(readRequests("GET /%ff%2F%zz")[0].text, "get /�/%zz");
  assert.equal(readRequests("GET /%252541")[0].text, "get /%41");
});

test("unrecognized rows are never repaired", () => {
  const invalid = ["GET", "no method", "GET / HTTP/9.1", "GET /A B", "GET *", "GET http://"];
  assert.ok(readRequests(invalid.join("\n")).every(row => row.unreadable));
  assert.equal(readRequests("OPTIONS * HTTP/1.1")[0].text, "options *");
});

test("physical line and character limits are enforced without truncation", () => {
  assert.equal(readRequests("GET /\n".repeat(200)).length, 200);
  assert.throws(() => splitLines("GET /\n".repeat(201)), /200/);
  assert.throws(() => readRequests("  "), /request/);
  const long = "GET /" + "🙂".repeat(3995);
  assert.equal(readRequests(long)[0].text, long.toLowerCase());
  assert.throws(() => readRequests("GET /\n" + long + "a"), /Line 2/);
  const rows = readRequests("POST /\n\n" + "a".repeat(4000) + "\nGET /");
  assert.ok(rows[0].unreadable);
  assert.equal(rows[1].line, 4);
});
