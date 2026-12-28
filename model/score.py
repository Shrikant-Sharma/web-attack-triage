"""Score a request text: cut it into windows, look up a weight for each short piece, keep the worst window."""
import json
from typing import NamedTuple

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from get_data import ROOT

SIZE, STEP = 60, 30  # characters in a window, and how far on the next one starts
CALM = 20            # added to the count of pieces, so that a very short text is not judged on three of them
VECTOR = HashingVectorizer(analyzer="char", ngram_range=(2, 4), n_features=2**19, alternate_sign=False,
                           norm=None, binary=True, lowercase=False)
APP = ROOT / "app/src"
BLOCK = 2048
WORKERS = 4


class Model(NamedTuple):
    weights: np.ndarray
    intercept: float
    scale: float = 1.0  # the rounded weights are whole numbers times this
    cuts: tuple = ()    # above the first: attack. Above the second: likely attack. Above the third: likely clean.


def windows(text):
    if len(text) <= SIZE:
        return [text]
    return [text[i:i + SIZE] for i in (*range(0, len(text) - SIZE, STEP), len(text) - SIZE)]


def features(parts):
    """One row for each window, a 1 for each piece it holds, and what the sum is divided by."""
    X = VECTOR.transform(parts)
    return X, np.sqrt(np.diff(X.indptr) + CALM)


def worst(texts, model):
    """For each text, the highest margin of its windows and that window."""
    cut = [windows(text) for text in texts]
    X, size = features([part for parts in cut for part in parts])
    # The same steps in the same order as in score.ts, so that both land on the same side of a line.
    values = X @ model.weights * model.scale / size + model.intercept
    ends = np.cumsum([len(parts) for parts in cut])
    margins, shown = [], []
    for parts, own in zip(cut, np.split(values, ends[:-1])):
        top = int(np.argmax(own))
        margins.append(own[top])
        shown.append(parts[top])
    return np.array(margins), shown


def worst_all(texts, model, pool):
    jobs = [pool.submit(worst, texts[i:i + BLOCK], model) for i in range(0, len(texts), BLOCK)]
    margins, shown = zip(*(job.result() for job in jobs))
    return np.concatenate(margins), [part for parts in shown for part in parts]


def load_model():
    """The rounded weights that the Worker uses. Every reported number comes from these."""
    settings = json.loads((APP / "model.json").read_text(encoding="utf-8"))
    weights = np.fromfile(APP / "weights.bin", dtype=np.int8).astype(float)
    return Model(weights, settings["intercept"], settings["scale"], tuple(settings["cuts"]))


def score99(margin, cuts):
    """1 to 20 attack, 21 to 50 likely attack, 51 to 80 likely clean, 81 to 99 clean."""
    attack, likely, watch = cuts
    if margin > attack:
        return 1 + min(19, int(20 * np.exp(attack - margin)))
    if margin > likely:
        return 21 + min(29, int(30 * (attack - margin) / (attack - likely)))
    if margin > watch:
        return 51 + min(29, int(30 * (likely - margin) / (likely - watch)))
    return 99 - int(18 * np.exp(margin - watch))


def label(score):
    return "attack" if score <= 20 else "likely attack" if score <= 50 else "likely clean" if score <= 80 else "clean"
