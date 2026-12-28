"""Fit logistic loss with the same permutation for each L2 penalty."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import tempfile

import numpy as np
from scipy.sparse import load_npz, save_npz
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import average_precision_score

from get_data import DATA

SEED = 2026
ALPHAS = (1e-4, 1e-5, 1e-6, 1e-7)
EPOCHS = 5
BLOCK = 8192
VECTOR = HashingVectorizer(analyzer="char", ngram_range=(3, 5), n_features=2**18,
                           alternate_sign=False, norm="l2", binary=True, lowercase=True)


def load_inputs():
    with np.load(DATA / "rows.npz") as source:
        rows = dict(source)
    with (DATA / "texts.jsonl").open(encoding="utf-8") as stream:
        texts = [json.loads(line) for line in stream]
    return rows, texts


def save_block(path, texts):
    save_npz(path, VECTOR.transform(texts), compressed=False)


def fit(rows, texts):
    rng = np.random.default_rng(SEED)
    train = rng.permutation(np.flatnonzero(rows["part"] == "train"))
    valid = np.flatnonzero(rows["part"] == "validation")
    models = [SGDClassifier(loss="log_loss", alpha=a, random_state=SEED, average=True)
              for a in ALPHAS]
    # The full sparse matrix and working copies exceed available RAM. Hash
    # shuffled blocks once, then reuse them across penalties and passes.
    with tempfile.TemporaryDirectory(dir=DATA) as directory:
        blocks = []
        with ProcessPoolExecutor(max_workers=4) as pool:
            jobs = []
            for start in range(0, len(train), BLOCK):
                idx = train[start:start + BLOCK]
                path = Path(directory) / f"{start}.npz"
                blocks.append((path, rows["y"][idx]))
                jobs.append(pool.submit(save_block, path, [texts[i] for i in rows["tid"][idx]]))
            validation_blocks = []
            for start in range(0, len(valid), BLOCK):
                idx = valid[start:start + BLOCK]
                path = Path(directory) / f"val_{start}.npz"
                validation_blocks.append(path)
                jobs.append(pool.submit(save_block, path, [texts[i] for i in rows["tid"][idx]]))
            for i, job in enumerate(jobs, 1):
                job.result()
                if i % 10 == 0 or i == len(jobs):
                    print(f"Hashed {i} of {len(jobs)} training and validation blocks", flush=True)
        for epoch in range(EPOCHS):
            for i in rng.permutation(len(blocks)):
                path, y = blocks[i]
                X = load_npz(path)
                for model in models:
                    model.partial_fit(X, y.astype(np.int8), classes=[0, 1])
            print(f"Pass {epoch+1} of {EPOCHS}", flush=True)
        predictions = []
        for path in validation_blocks:
            X = load_npz(path)
            predictions.append([model.decision_function(X) for model in models])
        margins = np.concatenate(predictions, axis=1)
    ap = [average_precision_score(rows["y"][valid], values) for values in margins]
    # Ties go to the stronger penalty. Keep validation out of the fitted weights.
    best = int(np.argmax(ap))
    chosen = models[best]
    np.savez(DATA / "model.npz", weights=chosen.coef_[0], intercept=chosen.intercept_[0],
             alphas=ALPHAS, validation_ap=ap, best=best, validation=margins[best],
             validation_records=rows["record"][valid])
    print("Validation AP", dict(zip(ALPHAS, map(float, ap))), "selected", ALPHAS[best])


if __name__ == "__main__":
    fit(*load_inputs())
