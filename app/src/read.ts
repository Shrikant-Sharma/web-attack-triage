export type Parsed = { line: number; text: string; method?: string; unreadable?: true };

const combined = /^\S+ \S+ \S+ \[\d{2}\/[a-zA-Z]{3}\/\d{4}:\d{2}:\d{2}:\d{2} [+-]\d{4}\] "((?:[^"\\]|\\.)*)" (?:[1-5]\d\d|-) (?:\d+|-) "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)"$/;
const request = /^([A-Z][A-Z0-9_-]*) (\/\S*|\*|https?:\/\/[^/?#\s]+\S*)(?: HTTP\/(?:1\.[01]|[23](?:\.0)?))?$/;
const field = /^([a-zA-Z0-9!#$%&'*+.^_|~-]+):[ \t]*(.*)$/;
// The same rules as model/request_text.py. The score reads only what a stranger can write.
const spaces = /[\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/g;
const breaks = /[\r\n]+/g;
const odd = /['<>`\\]|\$[({]|\{ *[:;|]|\.\.[/\\]|\/etc\/|\|\||[\x00-\x08\n-\x1f]/;
const unread = new Set(["host", "authorization", "proxy-authorization", "content-length", "date",
  "etag", "priority", "te", "x-client-data"]);
const authority = /^https?:\/\/[^/?#]*/i;
const LIMIT = 4000;
const decoder = new TextDecoder("utf-8", { ignoreBOM: true });

export function splitLines(input: string): string[] {
  if (typeof input !== "string" || !input.trim()) throw new Error("Enter at least one request.");
  const lines = input.split(/\r?\n/);
  if (lines.at(-1) === "") lines.pop();
  if (lines.length > 200) throw new Error("Use at most 200 lines.");
  for (const [i, line] of lines.entries()) {
    if (line.length > LIMIT && (line.length > 2 * LIMIT || Array.from(line).length > LIMIT)) {
      throw new Error("Line " + (i + 1) + " exceeds 4,000 characters.");
    }
  }
  return lines;
}

function decodeOnce(text: string) {
  // Match urllib.unquote even with malformed escapes. A plus stays a plus.
  if (!text.includes("%")) return text;
  try { return decodeURIComponent(text); } catch {
    return text.replace(/(?:%[\da-fA-F]{2})+/g, encoded => {
      const bytes = new Uint8Array(encoded.length / 3);
      for (let i = 0; i < bytes.length; i++) bytes[i] = parseInt(encoded.slice(3*i+1, 3*i+3), 16);
      return decoder.decode(bytes);
    });
  }
}

const decode = (text: string) => decodeOnce(decodeOnce(text));

function unquote(value: string) {
  // Match from_log in Python. Preserve doubled backslashes in the evidence.
  return value.replaceAll('\\"', '"');
}

export function scoredText(target: string, headers: [string, string][], body: string) {
  target = target.replace(authority, "") || "/";
  if (target.startsWith("?")) target = "/" + target;
  // A line break inside an address or a header is a sign of its own.
  const parts = [decode(target).replace(breaks, "␤")];
  if (body) parts.push(decode(body));
  for (const [key, value] of headers) {
    const name = key.toLowerCase();
    if (!value || unread.has(name) || /^(?:if|sec)-/.test(name)) continue;
    // An ordinary header value is left out. Cookies are looked at one by one.
    for (const raw of name === "cookie" ? value.split(";") : [value]) {
      let piece = decode(raw);
      if (name === "referer" || name === "origin") piece = piece.replace(authority, "");
      if (odd.test(piece)) parts.push(piece.replace(breaks, "␤"));
    }
  }
  const text = parts.join("\n").replaceAll("+", " ").replace(spaces, " ").replace(/^ | $/g, "").toLowerCase();
  return text.length > LIMIT ? Array.from(text).slice(0, LIMIT).join("") : text;
}

export function readRequests(input: string): Parsed[] {
  const lines = splitLines(input);
  const results: Parsed[] = [];
  for (let i = 0; i < lines.length;) {
    const line = i + 1;
    const original = lines[i++];
    const log = combined.exec(original);
    const first = request.exec(log ? unquote(log[1]) : original);
    if (!first || (first[2] === "*" && first[1] !== "OPTIONS")) {
      results.push({ line, text: original, unreadable: true });
      continue;
    }
    const [, method, target] = first;
    const headers: [string, string][] = [];
    let body = "";
    if (log) {
      if (log[2] !== "-") headers.push(["referer", unquote(log[2])]);
      if (log[3] !== "-") headers.push(["user-agent", unquote(log[3])]);
    } else {
      while (i < lines.length) {
        const header = field.exec(lines[i]);
        if (!header || combined.test(lines[i])) break;
        headers.push([header[1].toLowerCase(), header[2].trim()]);
        i++;
      }
      // Only consume body lines after an explicit HTTP header separator.
      if (lines[i] === "") {
        i++;
        if (/^(POST|PUT|PATCH)$/.test(method) || headers.some(([name]) => /^content-(?:type|length)$/.test(name))) {
          const start = i;
          while (i < lines.length && !request.test(lines[i]) && !combined.test(lines[i])) i++;
          body = lines.slice(start, i).join("\n");
        }
      }
    }
    const raw = i === line ? original : lines.slice(line - 1, i).join("\n");
    if (raw.length > LIMIT && Array.from(raw).length > LIMIT) results.push({ line, text: original, unreadable: true });
    else results.push({ line, method, text: scoredText(target, headers, body) });
  }
  return results;
}
