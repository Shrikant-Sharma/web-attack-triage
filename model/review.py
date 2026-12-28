"""Prepare local, private review files. Never overwrite an analyst's answers."""
import csv
import json
import re

import numpy as np

from get_data import DATA, ROOT
from score import score99
from train import SEED

REVIEW = ROOT / "results" / "label_check.csv"
SAMPLE = DATA / "llama_sample.json"
SENSITIVE = re.compile(
    r"(?i)(\b[\w.-]*(?:pass(?:word|wd)?|pwd|user(?:name)?|login|email|auth|secret|token|"
    r"session|sid|key|nonce|signature|credential|credit|card|phone|address)[\w.-]*\s*[:=])[^&\s;]*"
)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.\w+")
ADDRESS = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
OPAQUE = re.compile(r"[\w+/=-]{32,}|\d{9,}")
HEADERS = re.compile(r"(?im)^(cookie|authorization|proxy-authorization):[^\n]*")


def redact(text):
    text = HEADERS.sub(r"\1: [removed]", text)
    text = SENSITIVE.sub(r"\1[removed]", text)
    for pattern in (EMAIL, ADDRESS, OPAQUE):
        text = pattern.sub("[removed]", text)
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", text)


def safe_cell(text):
    # A leading spreadsheet operator must not turn request text into a formula.
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def sample_indices(count):
    return np.random.default_rng(SEED).choice(count, 200, replace=False)


def write_review(test, cuts, texts):
    normal = np.flatnonzero(~test["y"])
    risk = test["scores"][0]
    worst = normal[np.argsort(-risk[normal], kind="stable")[:100]]
    if len(worst) != 100:
        raise ValueError("Not enough normal requests for review")
    if REVIEW.exists():
        with REVIEW.open(encoding="utf-8-sig", newline="") as stream:
            old = list(csv.DictReader(stream))
        if [int(row["record"]) for row in old] != test["record"][worst].tolist():
            raise ValueError("Review sample changed. Preserve the existing review before continuing.")
        print("Keeping the existing review file")
        return
    with REVIEW.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
        writer.writerow(["rank", "record", "date", "score", "class", "group", "request", "verdict"])
        for rank, i in enumerate(worst, 1):
            score = score99(risk[i], cuts)
            label = ("attack" if score <= 20 else "likely attack" if score <= 50 else
                     "likely clean" if score <= 80 else "clean")
            writer.writerow([rank, test["record"][i], test["day"][i], score, label, test["group"][i],
                             safe_cell(redact(texts[test["tid"][i]])), ""])


def load_texts(wanted):
    with (DATA / "texts.jsonl").open(encoding="utf-8") as stream:
        texts = {i: json.loads(line) for i, line in enumerate(stream) if i in wanted}
    return texts


def prepare_sample():
    with np.load(DATA / "rows.npz") as rows:
        indices = np.flatnonzero(rows["part"] == "test")
        chosen = indices[sample_indices(len(indices))]
        records, tids = rows["record"][chosen], rows["tid"][chosen]
    texts = load_texts(set(tids))
    sample = [{"record": int(record), "request": redact(texts[tid])}
              for record, tid in zip(records, tids)]
    encoded = json.dumps(sample, ensure_ascii=False).encode()
    if SAMPLE.exists() and SAMPLE.read_bytes() != encoded:
        raise ValueError("Refusing to change an existing benchmark sample")
    SAMPLE.write_bytes(encoded)
    print("Prepared private benchmark sample")


def main():
    prepare_sample()
    with np.load(DATA / "test.npz") as src:
        test = dict(src)
    with np.load(DATA / "calibration.npz") as src:
        cuts = src["cuts"][0]
    with np.load(DATA / "rows.npz") as rows:
        if not np.array_equal(test["record"], rows["record"][rows["part"] == "test"]):
            raise ValueError("Test records changed. Run score.py first.")
    write_review(test, cuts, load_texts(set(test["tid"])))
    print("Prepared private review table")


if __name__ == "__main__":
    main()
