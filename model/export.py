"""Round the weights to whole numbers, set the three lines, and write what the Worker needs."""
from concurrent.futures import ProcessPoolExecutor
import json
import random

import numpy as np

from get_data import DATA
from request_text import scored_text
from score import APP, CALM, SIZE, STEP, WORKERS, Model, features, score99, worst, worst_all
import sites
from stats_triage import cutoff

LIMITS = (1000, 100, 10)  # one ordinary request in this many may cross the line


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def constructed(i):
    # Made-up texts for the public test, never rows of a collection.
    pieces = ("a", "/a", "a b", "é", "ς", "🙂", "i̇", "a0/", "ß", "<b>", "../", "' or 1=1")
    return pieces[i % len(pieces)] * (i % 40 + 1) + str(i) + "/" + str(i * 7919)


def raw_requests(count=1000):
    """Made-up requests with what can go wrong in an address, a header or a body, and the text they become."""
    bits = ("/", "a", "%2520b", "?q=%3Cscript%3E", "%c3%a9", "%ff%c0%af", "%zz", "+", "%0d%0aset-cookie:x=1", "İ", "ΑΣ", "🙂",
            "%F0%9F%99%82", "\u00a0 ", "%00", "${jndi:ldap://a}", "..%5c..%2f", "%", "%2", "&x=1", "'", "\t", "%E2%80%A8", "{ |")
    names = ("user-agent", "referer", "origin", "cookie", "accept", "host", "authorization", "if-match", "sec-ch-ua", "x-id")
    rng = random.Random(3)
    text = lambda most: "".join(rng.choices(bits, k=rng.randrange(most)))
    for _ in range(count):
        target = rng.choice(("/", "https://a.example/", "http://b.example?")) + text(6)
        headers = [(rng.choice(names), rng.choice(("", "https://c.example/", "a=1; b=")) + text(4)) for _ in range(rng.randrange(4))]
        body = rng.choice(("", text(6)))
        yield [target, headers, body, scored_text(target, headers, body)]


def references(texts, model):
    """What the TypeScript has to reproduce: margin, score, and the pieces counted in the worst window."""
    margins, shown = worst(texts, model)
    counts = np.diff(features(shown)[0].indptr)
    return [[float(m), score99(m, model.cuts), int(n)] for m, n in zip(margins, counts)]


def main(pool):
    with np.load(DATA / "model.npz") as source:
        exact = Model(source["weights"], float(source["intercept"]))
    scale = float(np.abs(exact.weights).max()) / 127
    rounded = np.rint(exact.weights / scale).astype(np.int8)
    model = Model(rounded.astype(float), exact.intercept, scale)
    texts = [text for _, text in sites.load("validation")]
    margins, _ = worst_all(texts, model, pool)
    cuts = [cutoff(margins, limit) for limit in LIMITS]
    model = model._replace(cuts=cuts)
    rounded.tofile(APP / "weights.bin")
    save(APP / "model.json", dict(size=SIZE, step=STEP, calm=CALM, scale=scale, intercept=exact.intercept, cuts=cuts))
    before, _ = worst_all(texts, exact, pool)
    moved = sum(score99(a, cuts) != score99(b, cuts) for a, b in zip(before, margins))
    print(f"{rounded.nbytes:,} bytes, {np.count_nonzero(rounded):,} weights in use, lines {np.round(cuts, 3)}")
    print(f"Rounding moved {moved:,} of {len(texts):,} scores, the largest margin change is {np.abs(before - margins).max():.3f}")
    save(APP.parent / "tests/reference.json", references([constructed(i) for i in range(1000)], model))
    save(APP.parent / "tests/reading.json", list(raw_requests()))
    held_out = [text for _, text in sites.load("test")]
    sample = [held_out[i] for i in np.random.default_rng(2026).choice(len(held_out), 10_000, replace=False)]
    save(DATA / "speed.json", sample)
    save(DATA / "parity.json", references(sample[:1000], model))


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as workers:
        main(workers)
