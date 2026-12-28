"""Metrics conditional on a fixed model and validation cutoffs."""
import numpy as np


def cutoff(normal_scores, denominator):
    """Flag scores strictly above this value to keep ties inside the budget."""
    scores = np.asarray(normal_scores, dtype=float)
    if denominator <= 1 or not scores.size or not np.isfinite(scores).all():
        raise ValueError("Need finite normal scores and a denominator greater than one")
    k = len(scores) // denominator
    return float(np.partition(scores, -k - 1)[-k - 1])


def summarize(y, risk, groups, cuts, repeats=500, seed=2026):
    """Return (estimate, lower, upper, valid draws) for AP, then recall/FPR per cut."""
    y, risk, groups = np.asarray(y), np.asarray(risk, dtype=float), np.asarray(groups)
    if y.ndim != 1 or y.shape != risk.shape or y.shape != groups.shape:
        raise ValueError("Labels, scores and groups must be parallel vectors")
    if not np.isin(y, [0, 1]).all() or not np.isfinite(risk).all():
        raise ValueError("Need binary labels and finite scores")
    if not len(y):
        return [(np.nan, np.nan, np.nan, 0)] * (1 + 2 * len(cuts))

    # Sort on negative risk so the highest scores come first. Count tied scores
    # together. A cut exactly equal to a score excludes the entire tie.
    levels, rank = np.unique(-risk, return_inverse=True)
    stops = np.searchsorted(levels, -np.asarray(cuts), side="left")
    names, group = np.unique(groups, return_inverse=True)
    n = len(names)
    # Collapse identical (group, score, label) triples once before resampling.
    keys, counts = np.unique((rank * 2 + y.astype(int)) * n + group, return_counts=True)
    bins, group_index = np.divmod(keys, n)

    def measure(multiplicity):
        weights = counts * multiplicity[group_index]
        totals = np.bincount(bins, weights, minlength=2 * len(levels)).reshape(-1, 2)
        fp, tp = np.vstack(([0, 0], totals)).cumsum(axis=0).T
        with np.errstate(invalid="ignore", divide="ignore"):
            precision = tp[1:] / (fp[1:] + tp[1:])
            # Empty bins before the first sampled row contribute no recall.
            ap = np.nansum(precision * totals[:, 1]) / tp[-1]
            rates = np.column_stack((tp[stops] / tp[-1], fp[stops] / fp[-1]))
        return np.r_[ap, rates.ravel()]

    point = measure(np.ones(n, dtype=int))
    rng = np.random.default_rng(seed)
    draws = np.empty((repeats, len(point)))
    for i in range(repeats):
        copies = np.bincount(rng.integers(n, size=n), minlength=n)
        draws[i] = measure(copies)

    # A lone group cannot show between-group variation for its class.
    positives = len(np.unique(group[y == 1])) >= 2
    negatives = len(np.unique(group[y == 0])) >= 2
    supported = [positives and negatives] + [positives, negatives] * len(cuts)
    results = []
    for estimate, sample, enough in zip(point, draws.T, supported):
        valid = sample[np.isfinite(sample)]
        lo, hi = (np.nan, np.nan)
        if enough and len(valid) >= 2:
            lo, hi = np.percentile(valid, [2.5, 97.5])
        results.append((float(estimate), float(lo), float(hi), len(valid)))
    return results
