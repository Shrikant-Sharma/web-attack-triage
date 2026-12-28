"""Export a symmetric int8 model and scikit-learn references for Node."""
import json

import numpy as np

from get_data import DATA, ROOT
from score import score99
from train import SEED, VECTOR, load_inputs

APP = ROOT / "app"
SRC = APP / "src"


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def synthetic(i):
    # This public suite uses constructed fragments, never rows from either site.
    fragments = ["a", "/a", "a\tb", "A  B", "é", "Σ", "🙂", "İ", "\n\t ", "a0/", "\u0085", "ß"]
    return fragments[i % len(fragments)] * (i % 7 + 1) + str(i) + "/" + str(i * 7919)


def main():
    rows, texts = load_inputs()
    with np.load(DATA / "model.npz") as source:
        weights = source["weights"]
        intercept = float(source["intercept"])
        valid_records = source["validation_records"]
    with np.load(DATA / "calibration.npz") as source:
        cuts = source["cuts"][0].tolist()
    valid = rows["part"] == "validation"
    if not np.array_equal(rows["record"][valid], valid_records):
        raise ValueError("Re-run training with this split")
    scale = float(np.max(np.abs(weights))) / 127
    if not scale > 0 or weights.shape != (2**18,):
        raise ValueError("Unexpected fitted model")
    quantized = np.rint(weights / scale).clip(-127, 127).astype(np.int8)
    quantized.tofile(SRC / "weights.bin")
    save(SRC / "model.json", dict(scale=scale, intercept=intercept, cuts=cuts))
    # Full precision is only for a second, independent parity check.
    weights.astype("<f8").tofile(DATA / "full.f64")

    def reference(lines, full=False):
        X = VECTOR.transform(lines)
        margins = X @ quantized.astype(float) * scale + intercept
        floats = X @ weights + intercept if full else None
        expected = []
        for i, margin in enumerate(margins):
            entry = [float(margin), score99(margin, cuts), int(X.indptr[i+1] - X.indptr[i])]
            if full:
                entry.extend([float(floats[i]), score99(floats[i], cuts)])
            expected.append(entry)
        return expected

    save(APP / "tests" / "reference.json", reference([synthetic(i) for i in range(1000)]))
    test = np.flatnonzero(rows["part"] == "test")
    selected = np.random.default_rng(SEED).choice(test, 10_000, replace=False)
    sample = [texts[i] for i in rows["tid"][selected]]
    save(DATA / "speed.json", sample)
    save(DATA / "parity.json", reference(sample[:1000], full=True))

    # Check the original limits after rounding, without tuning on test data.
    ids = rows["tid"][valid & ~rows["y"]]
    normal = np.array([row[0] for row in reference([texts[i] for i in ids])])
    save(DATA / "rounding.json", dict(total=len(normal),
         flags=[int((normal > c).sum()) for c in cuts]))
    print("Bytes", quantized.nbytes, "validation flags", [int((normal > c).sum()) for c in cuts])


if __name__ == "__main__":
    main()
