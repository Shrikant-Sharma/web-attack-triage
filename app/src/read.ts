export type Parsed = { line: number; text: string; unreadable?: true };

const combined = /^\S+ \S+ \S+ \[\d{2}\/[a-zA-Z]{3}\/\d{4}:\d{2}:\d{2}:\d{2} [+-]\d{4}\] "((?:[^"\\]|\\.)*)" (?:[1-5]\d\d|-) (?:\d+|-) "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)"$/;
const request = /^([A-Z][A-Z0-9_-]*) (\/\S*|\*|https?:\/\/[^/?#\s]+\S*)(?: HTTP\/(?:1\.[01]|[23](?:\.0)?))?$/;
const field = /^([a-zA-Z0-9!#$%&'*+.^_|~-]+):[ \t]*(.*)$/;
// Keep the training fields in order. Host and Authorization are not features.
const names = ["user-agent", "referer", "origin", "cookie", "content-type", "accept",
  "accept-language", "accept-encoding", "dnt", "connection"];
const decoder = new TextDecoder("utf-8", { ignoreBOM: true });

export function splitLines(input: string): string[] {
  if (typeof input !== "string" || !input.trim()) throw new Error("Enter at least one request.");
  const lines = input.split(/\r?\n/);
  if (lines.at(-1) === "") lines.pop();
  if (lines.length > 200) throw new Error("Use at most 200 lines.");
  for (const [i, line] of lines.entries()) {
    if (line.length > 4000 && (line.length > 8000 || Array.from(line).length > 4000)) {
      throw new Error("Line " + (i + 1) + " exceeds 4,000 characters.");
    }
  }
  return lines;
}

function decode(text: string) {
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

function unquote(value: string) {
  return value.replace(/\\(["\\])/g, "$1");
}

function canonical(method: string, target: string, headers: Map<string, string>, body: string) {
  let path = target.replace(/^https?:\/\/[^/?#]*/, "") || "/";
  if (path.startsWith("?")) path = "/" + path;
  const parts = [method + " " + path];
  for (const name of names) {
    const value = headers.get(name);
    if (value) parts.push(name + ": " + (name === "dnt" ? value.replace(/^([01])\.0$/, "$1") : value));
  }
  if (body) parts.push("", body);
  return decode(decode(parts.join("\n"))).toLowerCase();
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
    const headers = new Map<string, string>();
    let body = "";
    if (log) {
      if (log[2] !== "-") headers.set("referer", unquote(log[2]));
      if (log[3] !== "-") headers.set("user-agent", unquote(log[3]));
    } else {
      while (i < lines.length) {
        const header = field.exec(lines[i]);
        if (!header || combined.test(lines[i])) break;
        headers.set(header[1].toLowerCase(), header[2].trim());
        i++;
      }
      // Only consume body lines after an explicit HTTP header separator.
      if (lines[i] === "") {
        i++;
        if (/^(POST|PUT|PATCH)$/.test(method) || headers.has("content-type") || headers.has("content-length")) {
          const start = i;
          while (i < lines.length && !request.test(lines[i]) && !combined.test(lines[i])) i++;
          body = lines.slice(start, i).join("\n");
        }
      }
    }
    const text = canonical(method, target, headers, body);
    const raw = i === line ? original : lines.slice(line - 1, i).join("\n");
    if ((raw.length > 4000 && Array.from(raw).length > 4000) ||
        (text.length > 4000 && Array.from(text).length > 4000)) {
      results.push({ line, text: original, unreadable: true });
    } else results.push({ line, text });
  }
  return results;
}
