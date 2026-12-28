const SIZE = 1 << 19;
const encoder = new TextEncoder();

export interface Model {
  size: number;       // characters in a window
  step: number;       // how far on the next window starts
  calm: number;       // added to the count, so that a very short text is not judged on three pieces
  scale: number;
  intercept: number;
  cuts: number[];
}

interface Span {
  start: number;
  end: number;
  text: string;
  weight: number;
}

const wordPair = /^[\p{L}\p{N}_]{2}$/u;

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

export function displayScore(margin: number, cuts: number[]) {
  const [attack, likely, watch] = cuts;
  if (margin > attack) return 1 + Math.min(19, Math.floor(20 * Math.exp(attack - margin)));
  if (margin > likely) return 21 + Math.min(29, Math.floor(30 * (attack - margin) / (attack - likely)));
  if (margin > watch) return 51 + Math.min(29, Math.floor(30 * (likely - margin) / (likely - watch)));
  return 99 - Math.floor(18 * Math.exp(margin - watch));
}

export function classOf(score: number) {
  return score <= 20 ? "attack" : score <= 50 ? "likely attack" : score <= 80 ? "likely clean" : "clean";
}

// Where each character starts, in the string and in its UTF-8 bytes.
function positions(text: string) {
  const at: number[] = [], byteAt: number[] = [];
  let i = 0, b = 0;
  while (i < text.length) {
    at.push(i);
    byteAt.push(b);
    const code = text.codePointAt(i)!;
    i += code > 0xffff ? 2 : 1;
    b += code < 0x80 ? 1 : code < 0x800 ? 2 : code < 0x10000 ? 3 : 4;
  }
  at.push(i);
  byteAt.push(b);
  return { at, byteAt, length: at.length - 1 };
}

export function createScorer(weights: Int8Array, model: Model) {
  if (weights.length !== SIZE || !(model.scale > 0) || model.cuts.length !== 3) {
    throw new Error("Invalid request model");
  }
  // This is synchronous. Stamps avoid allocating a set or clearing it for every window.
  const seen = new Uint32Array(SIZE);
  let stamp = 0;
  function nextStamp() {
    stamp = (stamp + 1) >>> 0;
    if (stamp === 0) {
      seen.fill(0);
      stamp = 1;
    }
  }

  // Share each weight of the worst window among its characters. The stretches with the highest sums are the evidence.
  function evidence(text: string, at: number[], index: Int32Array, from: number, to: number) {
    const share = new Float64Array(to - from);
    nextStamp();
    for (let i = from; i + 2 <= to; i++) {
      for (let n = 2; n <= 4 && i + n <= to; n++) {
        const key = index[i * 3 + n - 2];
        if (seen[key] === stamp) continue;
        seen[key] = stamp;
        for (let k = i; k < i + n; k++) share[k - from] += weights[key] / n;
      }
    }
    // A window can end inside a word. Extend only the displayed mark past that edge.
    const joins = (i: number) => i > 0 && i + 1 < at.length &&
      wordPair.test(text.slice(at[i - 1], at[i + 1]));
    const spans: Span[] = [];
    while (spans.length < 3) {
      let best = 0, first = 0, last = 0, sum = 0, begin = 0;
      for (let i = 0; i < share.length; i++) {
        if (sum <= 0) {
          sum = 0;
          begin = i;
        }
        sum += share[i];
        if (sum > best) {
          best = sum;
          first = begin;
          last = i + 1;
        }
      }
      // What weighs less than a quarter of the strongest stretch is noise.
      if (best <= 0 || best < (spans[0]?.weight ?? 0) / 4) break;
      let left = from + first, right = from + last;
      while (joins(left)) left--;
      while (joins(right)) right++;
      share.fill(-Infinity, Math.max(0, left - from), Math.min(share.length, right - from));
      const start = at[left], end = at[right];
      spans.push({ start, end, text: text.slice(start, end), weight: best });
    }
    return spans;
  }

  return function scoreRequest(text: string) {
    const bytes = encoder.encode(text);
    const { at, byteAt, length } = positions(text);
    // One number for each piece of 2, 3 and 4 characters, by the place where it starts.
    const index = new Int32Array(length * 3);
    for (let start = 0; start + 2 <= length; start++) {
      for (let n = 2; n <= 4 && start + n <= length; n++) {
        index[start * 3 + n - 2] = Math.abs(murmur(bytes, byteAt[start], byteAt[start + n])) & (SIZE - 1);
      }
    }

    // The most suspicious window speaks for the request. Each different piece counts once in it.
    let margin = -Infinity, from = 0, count = 0;
    for (let start = 0; ; start += model.step) {
      if (start + model.size >= length) start = Math.max(0, length - model.size);
      const to = Math.min(length, start + model.size);
      let sum = 0, pieces = 0;
      nextStamp();
      for (let i = start; i + 2 <= to; i++) {
        for (let n = 2; n <= 4 && i + n <= to; n++) {
          const key = index[i * 3 + n - 2];
          if (seen[key] === stamp) continue;
          seen[key] = stamp;
          sum += weights[key];
          pieces++;
        }
      }
      const value = sum * model.scale / Math.sqrt(pieces + model.calm) + model.intercept;
      if (value > margin) {
        margin = value;
        from = start;
        count = pieces;
      }
      if (to === length) break;
    }

    const score = displayScore(margin, model.cuts);
    const spans = score > 80 ? [] : evidence(text, at, index, from, Math.min(length, from + model.size));
    return { margin, score, label: classOf(score), spans, count };
  };
}
