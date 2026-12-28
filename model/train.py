"""Learn which short pieces an attack string brings into an ordinary request."""
from concurrent.futures import ProcessPoolExecutor
import json
import random

import numpy as np
from sklearn.linear_model import SGDClassifier

import attacks
from get_data import DATA
from score import SIZE, WORKERS, Model, features, windows, worst_all
import sites

SEED = 11
ROUNDS = 2       # how often the harmless windows that look worst are added
HARD = 0.05      # the share of the training requests that is added each time
PASSES, STRENGTH = 6, 3e-7
OFFICE = ("admin", "admin", "administrator", "backend", "dashboard", "manage", "wp-admin", "internal")


def load_rows():
    with np.load(DATA / "rows.npz") as source:
        rows = dict(source)
    with (DATA / "texts.jsonl").open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream], rows


def around(text, string, rng):
    """One window that shows the string, or at least 30 characters of a long one."""
    if len(text) <= SIZE:
        return text
    start, need = max(text.find(string), 0), min(len(string), SIZE // 2)
    low = min(max(0, start + need - SIZE), len(text) - SIZE)
    high = max(low, min(len(text) - SIZE, start + len(string) - need))
    at = rng.randint(low, high)
    return text[at:at + SIZE]


def fit(harmless, planted, hard):
    parts = harmless + hard + planted
    X, size = features(parts)
    X.data = np.repeat(1 / size, np.diff(X.indptr)).astype(np.float32)
    y = np.repeat([0, 1], [len(harmless) + len(hard), len(planted)])
    # Both sides weigh the same. A hard window counts as much as a planted one.
    weight = np.repeat([len(planted) / len(harmless), 1.0], [len(harmless), len(hard) + len(planted)])
    model = SGDClassifier(loss="log_loss", alpha=STRENGTH, max_iter=PASSES, tol=None, average=True, random_state=1)
    model.fit(X, y, sample_weight=weight)
    return Model(model.coef_[0], float(model.intercept_[0]))


def examples(rng):
    """Every ordinary request as it is, with an ordinary value put into it, and with an attack string put into it."""
    texts, rows = load_rows()
    strings, pages = attacks.collect(texts, rows)
    print({kind: sum(map(len, groups)) for kind, groups in strings.items()})
    visits = sites.load("train")
    values = attacks.ordinary_values(visits)
    base = [text for _, text in visits] + 2 * pages + 4 * sites.log_lines()
    # The recordings are of visitors, so the pages of a back office would only be known from scans.
    base += [f"/{rng.choice(OFFICE)}{text}" for text in rng.sample(base, len(base) // 40)]
    harmless, planted = [], []
    for text in base:
        cut = windows(text)
        harmless += rng.sample(cut, 3) if len(cut) > 3 else cut
        # The same places and the same text around them, so that only the string itself speaks for an attack.
        harmless.append(around(*attacks.ordinary(text, values, rng), rng))
        planted.append(around(*attacks.attack(text, strings, rng), rng))
    return base, harmless, planted


def main(pool):
    base, harmless, planted = examples(random.Random(SEED))
    print(f"{len(base):,} ordinary requests, {len(harmless):,} harmless windows", flush=True)
    every, hard = list(dict.fromkeys(base)), []
    for turn in range(ROUNDS + 1):
        model = fit(harmless, planted, hard)
        print("Fitted with", f"{len(hard):,}", "hard windows", flush=True)
        if turn < ROUNDS:
            margins, shown = worst_all(every, model, pool)
            hard += [shown[i] for i in np.argsort(-margins, kind="stable")[:int(HARD * len(every))]]
    np.savez(DATA / "model.npz", weights=model.weights, intercept=model.intercept)


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as workers:
        main(workers)
