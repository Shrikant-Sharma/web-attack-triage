"""Apply the fitted model and the frozen pattern baseline to the same requests."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from get_data import DATA, FILES, SR
from patterns import pattern_score
from request_text import csic_requests, group_key
from stats_triage import cutoff
from train import BLOCK, VECTOR, load_inputs

METHODS = ("Logistic", "Patterns")
DENOMINATORS = (1000, 10000, 100, 10)


def score_block(texts, weights, intercept):
    linear = VECTOR.transform(texts) @ weights + intercept
    return np.array([linear, [pattern_score(text) for text in texts]])


def risks(texts, model, pool):
    jobs = [pool.submit(score_block, texts[i:i + BLOCK], model["weights"], model["intercept"])
            for i in range(0, len(texts), BLOCK)]
    return np.concatenate([job.result() for job in jobs], axis=1)


def scores_for(rows, texts, keep, model, pool):
    # Identical requests need one prediction, but contribute once per occurrence.
    ids, expand = np.unique(rows["tid"][keep], return_inverse=True)
    return risks([texts[i] for i in ids], model, pool)[:, expand]


def score99(risk, cuts):
    """Interpolate inside each class without changing strict validation cutoffs."""
    attack, _, likely, watch = cuts
    if risk > attack:
        return 1 + min(19, int(20 * np.exp(attack - risk)))
    if risk > likely:
        return 21 + min(29, int(30 * (attack - risk) / (attack - likely)))
    if risk > watch:
        return 51 + min(29, int(30 * (likely - risk) / (likely - watch)))
    return 99 - int(18 * np.exp(risk - watch))


def second_site(model, pool):
    texts, labels = [], []
    for name, (_, count, _) in FILES.items():
        if name == SR:
            continue
        batch = list(csic_requests(name))
        if len(batch) != count:
            raise ValueError("Incomplete CSIC file")
        texts.extend(batch)
        labels.extend([name.startswith("anomalous")] * count)
    ids = {}
    groups = [ids.setdefault(group_key(text), len(ids)) for text in texts]
    exact = {}
    tid = [exact.setdefault(text, len(exact)) for text in texts]
    return dict(y=np.array(labels), group=np.array(groups), tid=np.array(tid),
                scores=risks(texts, model, pool))


def main(pool):
    rows, texts = load_inputs()
    with np.load(DATA / "model.npz") as source:
        model = dict(source)
    valid = rows["part"] == "validation"
    if not np.array_equal(model["validation_records"], rows["record"][valid]):
        raise ValueError("Validation split changed. Run train.py first.")
    # Only validation normals are needed to calibrate the pattern baseline.
    benign = ~rows["y"][valid]
    ids = rows["tid"][valid][benign]
    normal = np.array([model["validation"][benign],
                       [pattern_score(texts[i]) for i in ids]])
    cuts = np.array([[cutoff(values, d) for d in DENOMINATORS] for values in normal])
    for values, limits in zip(normal, cuts):
        for limit, d in zip(limits, DENOMINATORS):
            if (values > limit).sum() > len(values) // d:
                raise ValueError("Validation budget exceeded")
    np.savez(DATA / "calibration.npz", cuts=cuts, normal=normal)
    print("Saved calibration from validation normals", flush=True)
    test = rows["part"] == "test"
    np.savez(DATA / "test.npz", scores=scores_for(rows, texts, test, model, pool),
             **{key: rows[key][test] for key in ("record", "tid", "day", "y", "mask", "group", "new")},
             kinds=rows["kinds"])
    print("Scored test rows", flush=True)
    np.savez(DATA / "csic.npz", **second_site(model, pool))
    print("Scored CSIC test rows", flush=True)


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as workers:
        main(workers)
