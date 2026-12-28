const SIZE = 1 << 18;
const encoder = new TextEncoder();

// Python's Unicode whitespace includes four separators and NEL but excludes BOM.
const runs = /[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]{2,}/gu;

export interface Model {
  scale: number;
  intercept: number;
  cuts: number[];
}

interface Span {
  start: number;
  end: number;
  text: string;
  contribution: number;
}

function mix(k: number) {
  k = Math.imul(k, 0xcc9e2d51);
  return Math.imul((k << 15) | (k >>> 17), 0x1b873593);
}

// x86 MurmurHash3, seed zero. Read little-endian blocks without slicing the input.
export function murmur(bytes: Uint8Array, start = 0, end = bytes.length): number {
  let h = 0;
  let i = start;
  for (; i + 4 <= end; i += 4) {
    const k = bytes[i] | (bytes[i + 1] << 8) | (bytes[i + 2] << 16) | (bytes[i + 3] << 24);
    h ^= mix(k);
    h = Math.imul((h << 13) | (h >>> 19), 5) + 0xe6546b64;
  }
  if (i < end) {
    let tail = bytes[i];
    if (i + 1 < end) tail |= bytes[i + 1] << 8;
    if (i + 2 < end) tail |= bytes[i + 2] << 16;
    h ^= mix(tail);
  }
  h ^= end - start;
  h = Math.imul(h ^ (h >>> 16), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return h ^ (h >>> 16);
}

export function displayScore(risk: number, cuts: number[]) {
  const [attack, , likely, watch] = cuts;
  if (risk > attack) return 1 + Math.min(19, Math.floor(20 * Math.exp(attack - risk)));
  if (risk > likely) return 21 + Math.min(29, Math.floor(30 * (attack - risk) / (attack - likely)));
  if (risk > watch) return 51 + Math.min(29, Math.floor(30 * (likely - risk) / (likely - watch)));
  return 99 - Math.floor(18 * Math.exp(risk - watch));
}

export function classOf(score: number) {
  return score <= 20 ? "attack" : score <= 50 ? "likely attack" : score <= 80 ? "likely clean" : "clean";
}

// A normalized code point can represent several input characters or share a
// source character with another point (e.g. lowercasing dotted capital I).
function offsets(input: string, bytes: Uint8Array) {
  const starts: number[] = [], ends: number[] = [], byteAt: number[] = [];
  for (let i = 0; i < bytes.length; ++i) {
    if ((bytes[i] & 0xc0) !== 0x80) byteAt.push(i);
  }
  byteAt.push(bytes.length);
  let at = 0;
  function copyTo(limit: number) {
    while (at < limit) {
      const symbol = String.fromCodePoint(input.codePointAt(at)!);
      for (const _ of symbol.toLowerCase()) {
        starts.push(at);
        ends.push(at + symbol.length);
      }
      at += symbol.length;
    }
  }
  for (const match of input.matchAll(runs)) {
    copyTo(match.index!);
    starts.push(at);
    at += match[0].length;
    ends.push(at);
  }
  copyTo(input.length);
  return { starts, ends, byteAt };
}

export function createScorer(weights: Int8Array | Float64Array, model: Model) {
  if (weights.length !== SIZE || !(model.scale > 0) || model.cuts.length !== 4) {
    throw new Error("Invalid request model");
  }
  // This is synchronous. Stamps avoid allocating a set or clearing it for every line.
  const seen = new Uint32Array(SIZE);
  let stamp = 0;

  return function scoreRequest(input: string) {
    stamp = (stamp + 1) >>> 0;
    if (stamp === 0) {
      seen.fill(0);
      stamp = 1;
    }
    const text = input.toLowerCase().replace(runs, " ");
    const bytes = encoder.encode(text);
    const map = bytes.length === text.length && text.length === input.length &&
      !/[^\x00-\x7f]/.test(input) ? null : offsets(input, bytes);
    const length = map ? map.starts.length : text.length;
    let sum = 0, count = 0;
    const candidates: number[] = [];
    for (let start = 0; start + 3 <= length; start++) {
      const from = map ? map.byteAt[start] : start;
      for (let end = start + 3; end <= length && end <= start + 5; end++) {
        const to = map ? map.byteAt[end] : end;
        const index = Math.abs(murmur(bytes, from, to)) & (SIZE - 1);
        if (seen[index] === stamp) continue;
        seen[index] = stamp;
        count++;
        const weight = weights[index];
        sum += weight;
        // Credit each contributing index to its first occurrence only.
        if (weight > 0) {
          candidates.push(weight, map ? map.starts[start] : start, map ? map.ends[end - 1] : end);
        }
      }
    }
    const factor = model.scale / Math.sqrt(count || 1);
    const margin = sum * factor + model.intercept;
    const score = displayScore(margin, model.cuts);
    const spans: Span[] = [];
    while (spans.length < 3) {
      let best = 0, start = 0, end = 0;
      for (let i = 0; i < candidates.length; i += 3) {
        if (candidates[i] <= best) continue;
        const a = candidates[i + 1], b = candidates[i + 2];
        if (spans.some(s => a < s.end && b > s.start)) continue;
        best = candidates[i];
        start = a;
        end = b;
      }
      if (best === 0) break;
      spans.push({ start, end, text: input.slice(start, end), contribution: best * factor });
    }
    return { margin, score, label: classOf(score), spans, count };
  };
}
