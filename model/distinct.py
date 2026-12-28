"""Compare the cost of repeated alerts with the number of texts they cover."""
import numpy as np

from score import METHODS
from stats_triage import summarize
from train import SEED


def _rates(scores, groups, limits):
    if not len(scores):
        return ["—", "—"]
    metrics = summarize(np.zeros(len(scores), bool), scores, groups, limits, 500, SEED)
    cells = []
    for cut, (rate, lo, hi, _) in zip(limits, metrics[2::2]):
        cell = f"{(scores > cut).sum():,}/{len(scores):,} · {rate:.4%}"
        if np.isfinite(lo):
            cell += f" [{lo:.4%}, {hi:.4%}]"
        cells.append(cell)
    return cells


def distinct_table(test, second, cuts):
    lines = [
        "", "## False alarms with and without repeats", "",
        "Each cell gives false alarms divided by labeled normals and the resulting rate. "
        "**All** counts every occurrence. **Distinct** counts each normalized request text once "
        "within that population, keeping digits intact. Both use the same validation cutoffs. "
        "Brackets show 95% intervals from 500 draws of whole groups containing normals "
        f"(seed {SEED}). An observed zero can still miss rare false alarms.", "",
        "| Population | Method | All at 1/1,000 | Distinct at 1/1,000 | All at 1/10,000 | Distinct at 1/10,000 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    populations = [("All test", test, ~test["y"]),
                   ("Absent from training", test, test["new"] & ~test["y"])]
    for day in np.unique(test["day"]):
        populations.append((day, test, (test["day"] == day) & ~test["y"]))
    populations.append(("CSIC 2010", second, ~second["y"]))
    for label, data, keep in populations:
        normal = np.flatnonzero(keep)
        # Filter before deduplication so an attack or a different day cannot hide a normal.
        first = np.unique(data["tid"][normal], return_index=True)[1]
        distinct = normal[first]
        for method, scores, limits in zip(METHODS, data["scores"], cuts):
            all_rates = _rates(scores[normal], data["group"][normal], limits[:2])
            unique_rates = _rates(scores[distinct], data["group"][distinct], limits[:2])
            cells = [cell for pair in zip(all_rates, unique_rates) for cell in pair]
            lines.append("| " + " | ".join([label, method, *cells]) + " |")
    return lines
