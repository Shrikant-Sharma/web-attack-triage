"""A blind check on a real server log: 100 requests to judge by hand, without the model's answer next to them.

The first run writes results/to_judge.csv. Fill in the last column with attack or harmless, save it as
CSV, and run this again to write results/review.md.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import random

from get_data import LAST_DAYS, ROOT
from report import read_log
from score import WORKERS, label, load_model, score99, worst_all

SHEET = ROOT / "results/to_judge.csv"
REST = "clean or likely clean"
DRAWN = {"attack": 40, "likely attack": 30, REST: 30}
SEED = 2026


def safe_cell(text):
    # A leading spreadsheet operator must not turn request text into a formula.
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def plain(cell):
    return cell[1:] if cell.startswith("'") and safe_cell(cell[1:]) == cell else cell


def draw(groups, seed=SEED):
    rng = random.Random(seed)
    chosen = [(text, name) for name, number in DRAWN.items() for text in rng.sample(groups[name], number)]
    rng.shuffle(chosen)
    return chosen


def classes(texts, pool):
    """What the model in use says about each text, in the three groups of the draw."""
    model = load_model()
    names = [label(score99(margin, model.cuts)) for margin in worst_all(texts, model, pool)[0]]
    return [name if name in DRAWN else REST for name in names]


def prepare(texts, pool):
    groups = defaultdict(list)
    for text, name in zip(texts, classes(texts, pool)):
        groups[name].append(text)
    chosen = draw(groups)
    with SHEET.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
        writer.writerow(["number", "request", "verdict"])
        writer.writerows([number, safe_cell(text), ""] for number, (text, _) in enumerate(chosen, 1))
    print("Wrote", SHEET.relative_to(ROOT), "with", len(chosen), "requests to judge")


def pending(rows):
    """Validate the blinded sheet before scoring. Errors identify rows, never predictions."""
    numbers = Counter((row.get("number") or "").strip() for row in rows)
    expected = {str(n) for n in range(1, sum(DRAWN.values()) + 1)}
    missing = sorted(expected - numbers.keys(), key=int)
    repeated = sorted((n for n in expected if numbers[n] > 1), key=int)
    errors = []
    if missing:
        errors.append("Missing rows " + ", ".join(missing))
    if repeated:
        errors.append("Duplicate rows " + ", ".join(repeated))
    if numbers.keys() - expected:
        errors.append("Unexpected row numbers")
    texts = [plain(row.get("request") or "") for row in rows]
    if any(not text for text in texts) or len(set(texts)) != len(texts):
        errors.append("Requests must be present and distinct")
    if errors:
        raise SystemExit(". ".join(errors))
    verdicts = {row["number"]: (row.get("verdict") or "").strip().lower() for row in rows}
    if not any(verdicts.values()):
        return True
    invalid = [n for n, v in verdicts.items() if v not in {"attack", "harmless"}]
    if invalid:
        raise SystemExit("Missing or invalid verdicts for rows " + ", ".join(sorted(invalid, key=int)))
    return False


def count(rows, names):
    """For each class: how many were judged, and how many of them are attacks."""
    verdicts = [row["verdict"].strip().lower() for row in rows]
    if len(verdicts) != len(names) or set(verdicts) - {"attack", "harmless"}:
        raise SystemExit("Fill in each verdict with attack or harmless")
    return {name: (names.count(name), sum(v == "attack" for v, n in zip(verdicts, names) if n == name))
            for name in DRAWN}


def write_result(found, totals):
    lines = ["# A real log, judged by hand", "",
             "100 different requests from the 9th and the 22nd of each month of 2026 in secrepo.com's own access log, drawn at "
             "random within three groups. The author judged each one without seeing the model's answer. An attack here is a "
             "request that only makes sense for someone looking for a way in.", "",
             "| The model said | Different requests in the log | Judged | Attacks among them |", "|---|---:|---:|---:|"]
    lines += [f"| {name} | {totals[name]:,} | {judged} | {attacks} |" for name, (judged, attacks) in found.items()]
    (ROOT / "results/review.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


def main(pool):
    if not SHEET.exists():
        return prepare(sorted(set(read_log(LAST_DAYS))), pool)
    with SHEET.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if pending(rows):
        return print(SHEET.relative_to(ROOT), "waits for the author's verdicts")
    log = sorted(set(read_log(LAST_DAYS)))
    texts = [plain(row["request"]) for row in rows]
    if set(texts) - set(log):
        raise SystemExit("A request in the sheet is not in the log")
    write_result(count(rows, classes(texts, pool)), Counter(classes(log, pool)))


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as workers:
        main(workers)
