"""Report held-out performance at frozen operating points. No raw rows in Markdown."""
import json

import numpy as np

from get_data import DATA, ROOT
from distinct import distinct_table
from review import sample_indices
from score import DENOMINATORS, METHODS
from stats_triage import summarize
from train import EPOCHS, SEED

DRAWS = 500


def read(name):
    with np.load(DATA / f"{name}.npz") as stream:
        return dict(stream)


def estimate(metric, rate=False):
    point, low, high, valid = metric
    if np.isnan(point):
        return "—"
    fmt = ".4%" if rate else ".6f"
    value = format(point, fmt)
    if not np.isnan(low):
        value += f" [{low:{fmt}}, {high:{fmt}}]"
    if valid < DRAWS:
        value += f" ({valid})"
    return value


def population(lines, label, data, keep, cuts):
    y, groups = data["y"][keep], data["group"][keep]
    for method, scores, limits in zip(METHODS, data["scores"], cuts):
        risk = scores[keep]
        ap, r1, f1, r2, f2 = summarize(y, risk, groups, limits[:2], DRAWS, SEED)
        cells = [label, method, f"{y.sum():,} / {(~y).sum():,}", f"{len(np.unique(groups)):,}",
                 estimate(ap)]
        for limit, recall, fpr in ((limits[0], r1, f1), (limits[1], r2, f2)):
            tp = (y & (risk > limit)).sum()
            fp = (~y & (risk > limit)).sum()
            cells.extend([f"{tp:,} · {estimate(recall, True)}", f"{fp:,} · {estimate(fpr, True)}"])
        lines.append("| " + " | ".join(cells) + " |")


def table_header(lines):
    lines.extend(["", "| Population | Method | Attack / normal | Groups | AP | Found · recall at 1/1,000 | False alarms · rate | Found · recall at 1/10,000 | False alarms · rate |",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|"])


def comparison(lines, test, cuts):
    draw = sample_indices(len(test["y"]))
    y = test["y"][draw]
    lines.extend(["", "## Random sample for Llama", "",
                  f"Uniform sample without replacement, seed {SEED}. The {len(y)} records "
                  f"include {y.sum()} labeled attacks and {(~y).sum()} labeled normal requests. "
                  "A sample this small cannot resolve either target false-alarm rate. "
                  "AP and recall are undefined if there are no attacks.", ""])
    cache = DATA / "llama_answers.jsonl"
    answers = {}
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            if entry["status"] == "done":
                answers[entry["record"]] = entry["risk"]
    llama = np.array([answers.get(int(i), np.nan) for i in test["record"][draw]], dtype=float)
    good = np.isfinite(llama)
    if not good.any():
        lines.append("Llama 3.3 on Workers AI is pending. No valid model answers are available. "
                     "The two local methods below use the entire frozen sample.")
        good = np.ones(len(draw), dtype=bool)
    else:
        lines.append(f"Llama 3.3 70B on Workers AI returned {good.sum()} valid answers. "
                     f"Invalid replies total {sum(v is None for v in answers.values())}. "
                     f"Missing replies total {len(draw) - len(answers)}. "
                     "All three methods use the same rows with valid replies.")
    idx = draw[good]
    lines.extend(["", "Llama sees only a redacted request, without labels or local scores. Its decision "
                  "rule is risk above 50 on a 0–100 scale. Local methods use their 1/1,000 validation cut.",
                  "", "| Method | AP | Found | Recall | False alarms | False alarm rate |",
                  "|---|---:|---:|---:|---:|---:|"])
    methods = [(name, risk[idx], cut[0]) for name, risk, cut in zip(METHODS, test["scores"], cuts)]
    if np.isfinite(llama).any():
        methods.append(("Llama", llama[good], 50))
    for name, risk, limit in methods:
        y = test["y"][idx]
        ap, recall, fpr = summarize(y, risk, test["group"][idx], [limit], DRAWS, SEED)
        lines.append(f"| {name} | {estimate(ap)} | {(y & (risk > limit)).sum()} | "
                     f"{estimate(recall, True)} | {(~y & (risk > limit)).sum()} | {estimate(fpr, True)} |")


def main():
    test, second = read("test"), read("csic")
    model, calibration = read("model"), read("calibration")
    cuts = calibration["cuts"]
    with np.load(DATA / "rows.npz") as rows:
        valid = rows["part"] == "validation"
        val_y = rows["y"][valid]
    n = len(test["y"])
    count = test["y"].sum()
    new = test["new"]
    lines = ["# Web request ranking", "",
             f"Of {n:,} test requests, {count:,} are labeled attacks ({count/n:.4%}). "
             f"Among {new.sum():,} requests from groups absent in training, "
             f"the number of labeled attacks is {test['y'][new].sum():,}. "
             "All labeled test attacks fall on July 19. Unseen text groups can still repeat "
             "attack types that appeared in training. "
             "The corrected labels can be wrong. These traffic proportions apply only to this dataset.",
             "", f"The {count:,} labeled attacks come from {len(set(test['group'][test['y']])):,} "
             "groups. At the cutoff targeting 1 false alarm "
             f"in 1,000 validation normals, the model found "
             f"{(test['scores'][0, test['y']] > cuts[0, 0]).sum():,} of {count:,} labeled attacks "
             f"({(test['scores'][0, test['y']] > cuts[0, 0]).mean():.2%}) and flagged "
             f"{(test['scores'][0, ~test['y']] > cuts[0, 0]).sum():,} of {n-count:,} test normals "
             f"({(test['scores'][0, ~test['y']] > cuts[0, 0]).mean():.4%}).",
             "", "On CSIC, the same cutoff flagged "
             f"{(second['scores'][0] > cuts[0, 0]).sum():,} of {len(second['y']):,} requests, including "
             f"{(second['scores'][0, ~second['y']] > cuts[0, 0]).sum():,} of {(~second['y']).sum():,} "
             f"normal requests. Recall on CSIC is "
             f"{(second['scores'][0, second['y']] > cuts[0, 0]).mean():.2%}. "
             "Both sites use the same frozen thresholds.",
             "", "## Validation", "",
             f"Logistic loss with averaged stochastic gradient descent, {EPOCHS} passes, seed {SEED}. "
             "Sparse feature blocks keep the full matrix out of memory. "
             f"Validation has {val_y.sum():,} attacks and {(~val_y).sum():,} normals. "
             "Choose the highest validation average precision (AP), preferring stronger L2 regularization on ties. "
             "Training excludes the validation dates.", "",
             "| L2 strength | Validation AP | Selected |", "|---:|---:|---|"]
    for i, (a, ap) in enumerate(zip(model["alphas"], model["validation_ap"])):
        lines.append(f"| {a:g} | {ap:.6f} | {'yes' if i == model['best'] else ''} |")
    lines.extend(["", "The pattern baseline counts distinct matches among 25 fixed textbook signs. "
                  "A score equal to a cutoff stays below the alarm threshold. Ties can leave part of "
                  "the false-alarm budget unused. With fewer than 10,000 validation normals, "
             "the stricter threshold allows zero observed validation false alarms. "
             "The true tail rate remains uncertain.", "",
                  "| Method | Validation target | Raw risk must exceed | False alarms | Rate |",
                  "|---|---:|---:|---:|---:|"])
    for method, normal, limits in zip(METHODS, calibration["normal"], cuts):
        for denominator, limit in zip(DENOMINATORS, limits):
            fp = (normal > limit).sum()
            lines.append(f"| {method} | 1/{denominator:,} | {limit:.12g} | {fp:,} | {fp/len(normal):.5%} |")
    lines.extend(["", "For the displayed scale, the validation limits of 1/1,000 and 1/100 set the "
                  "upper edges of the attack and likely attack classes. For the remaining boundary "
                  "we use 1/10 as a working choice. Scores interpolate inside the bands. "
                  "The 1/10,000 limit is an additional evaluation point only.", "",
                  "## Held-out results", "",
                  "AP ranks continuous model margins or pattern counts. The two recall columns "
                  "use cutoffs frozen on validation. The adjoining columns show the actual false "
                  "alarms at those same cutoffs. An observed zero does not guarantee a zero rate. "
                  "Fewer than 10,000 normals cannot resolve the stricter target.", "",
                  f"Brackets show 95% percentile intervals from {DRAWS} draws of whole groups with "
                  f"replacement (seed {SEED}). Both methods use identical draws within each population. "
                  "Intervals condition on the fit and thresholds. Parentheses give the number of "
                  "defined draws when some are missing. A dash marks an undefined estimate. "
                  "Intervals are omitted when a required class has fewer than two groups. "
                  "Stable values across resamples can yield zero-width intervals."])
    table_header(lines)
    population(lines, "All test", test, np.ones(n, dtype=bool), cuts)
    population(lines, "Absent from training", test, new, cuts)
    for day in np.unique(test["day"]):
        population(lines, day, test, test["day"] == day, cuts)
    population(lines, "CSIC 2010", second, np.ones(len(second["y"]), dtype=bool), cuts)
    lines.extend(["", "CSIC is a separate site with different labels. Its anomalous requests "
                  "can include malformed traffic. No CSIC data was used for calibration.", "",
                  "## Attack types", "",
                  "Each type is compared with every normal test request. Other attacks are excluded. "
                  "An attack can carry multiple labels. Untyped positives remain in the overall test."])
    table_header(lines)
    absent = []
    for i, name in enumerate(test["kinds"]):
        of_type = (test["mask"] & (1 << i)) != 0
        if of_type.any():
            population(lines, name, test, ~test["y"] | of_type, cuts)
        else:
            absent.append(name)
    population(lines, "No subtype", test, test["mask"] == 0, cuts)
    if absent:
        lines.extend(["", "The following types have no test attacks. AP and recall are undefined. "
                      "Their false-alarm counts are the same as for all test normals.", ""])
        lines.extend(f"- {name}" for name in absent)
    lines.extend(distinct_table(test, second, cuts))
    comparison(lines, test, cuts)
    normal_idx = np.flatnonzero(~test["y"])
    worst = normal_idx[np.argsort(-test["scores"][0, normal_idx], kind="stable")[:100]]
    lines.extend(["", "## Label review", "", "Pending the author's review. No verdicts are included.", "",
                  f"The 100 highest-risk requests labeled normal represent {len(set(test['group'][worst]))} "
                  f"groups. Of the 100, {(test['scores'][0, worst] > cuts[0, 0]).sum()} crossed "
                  "the attack cutoff. A wrong label below the cutoff is not a false alarm. "
                  "Repeated requests are included. Order is by raw margin, with ties in original record "
                  "order. Mark each verdict as harmless or attack. The review is selective and cannot "
                  "estimate the error rate of all labels."])
    (ROOT / "results/model.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
