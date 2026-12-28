"""Split the attack collection by log time. Rows are kept apart from the table of distinct request texts."""
import csv
from datetime import datetime
import json

import numpy as np

from get_data import DATA, ROOT, SR
from request_text import from_sr, group_key

EXCLUDED_AGENT = "http://www.useragentstring.com/Firefox25.0_id_19710.php"
TRAIN_END = "2020-07-18T06:00:00"
VALID_END = "2020-07-19T00:00:00"
RECORDS = 907815
EXPECTED = {"train": (284071, 14947), "validation": (182601, 8257), "test": (41588, 371327)}


def partition(local_time):
    if local_time < TRAIN_END:
        return "train"
    return "validation" if local_time < VALID_END else "test"


def load_rows():
    days, ids, groups, attacks, masks, lines = [], [], [], [], [], []
    unique, group_ids, dates = {}, {}, {}
    missing = excluded = november = 0
    parts = []
    with (DATA / SR).open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        columns = reader.fieldnames
        kinds = columns[columns.index("000 - Normal") + 1:]
        for number, row in enumerate(reader, start=1):
            if not row["timestamp"]:
                if row["request_http_method"] or row["request_http_request"]:
                    raise ValueError("Unexpected undated request")
                missing += 1
                continue
            if row["request_user_agent"] == EXCLUDED_AGENT:
                excluded += 1
                continue
            date = row["timestamp"].split(":", 1)[0]
            if date == "01/Nov/2020":
                november += 1
                continue
            if date not in dates:
                dates[date] = datetime.strptime(date, "%d/%b/%Y").date().isoformat()
            text = from_sr(row)
            if text not in unique:
                gid = group_ids.setdefault(group_key(text), len(group_ids))
                unique[text] = len(unique), gid
            tid, gid = unique[text]
            attack = 1 - int(row["000 - Normal"])
            mask = sum(1 << i for i, kind in enumerate(kinds) if row[kind] == "1")
            if attack not in (0, 1) or (not attack and mask):
                raise ValueError(f"Inconsistent labels at record {number}")
            days.append(dates[date])
            parts.append(partition(dates[date] + "T" + row["timestamp"][12:20]))
            ids.append(tid)
            groups.append(gid)
            attacks.append(attack)
            masks.append(mask)
            lines.append(number)
    if (len(ids) + missing + excluded + november != RECORDS
            or excluded != 362 or missing != 2 or november != 4660):
        raise ValueError("Run get_data.py to check the input")
    with (DATA / "texts.jsonl").open("w", encoding="utf-8", newline="\n") as out:
        for text in unique:
            print(json.dumps(text, ensure_ascii=False), file=out)
    print(f"{len(unique):,} distinct texts, {len(group_ids):,} groups")
    return dict(day=np.array(days), part=np.array(parts), tid=np.array(ids, dtype=np.int32),
                group=np.array(groups, dtype=np.int32), y=np.array(attacks, dtype=bool),
                mask=np.array(masks, dtype=np.uint16), record=np.array(lines, dtype=np.int32),
                kinds=np.array(kinds)), columns, missing, excluded, november


def describe(data, columns, missing, excluded, november):
    y, day, group, part = (data[key] for key in ("y", "day", "group", "part"))
    for name, counts in EXPECTED.items():
        keep = part == name
        if (y[keep].sum(), (~y[keep]).sum()) != counts:
            raise ValueError(f"Unexpected {name} counts")
    train = part == "train"
    new = ~np.isin(group, group[train])
    np.savez(DATA / "rows.npz", **data, new=new)
    output = ["# Split by recorded log time", "",
              "Train before July 18 at 06:00. Validate from 06:00 through the end of July 18. "
              "Test from July 19 through July 29. All times use the clock printed in the log, "
              "without timezone conversion.", "",
              f"The initial calendar split put all 28 validation attacks and 289 of 290 test attacks "
              f"in a single user-agent category that the author identified as a labeling artifact. "
              f"Excluding all {excluded:,} exact matches before splitting lets us test on July 19, "
              "when there are still many labeled attacks. The split was revised after inspecting the "
              "initial labels. The revised test is not a blind external evaluation.", "",
              f"After the user-agent filter we removed {november:,} more records from November 1 "
              "because that date contains duplicates from July 17. "
              f"Also excluded {missing} records with no time, method or request target. "
              "See [data notes](../docs/data.md).", "",
              "The model takes the scanner's attack strings and the site's harmless pages from the training part only. "
              "The validation part served an earlier model and is left alone now. The later days are for testing.", "",
              "| Set | Attacks | Normal | Rows | Groups | Exact texts |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, keep in (("Train", train), ("Validation", part == "validation"),
                       ("Test", part == "test"), ("Test on unseen groups", (part == "test") & new)):
        output.append(f"| {name} | {y[keep].sum():,} | {(~y[keep]).sum():,} | {keep.sum():,} | "
                      f"{len(set(group[keep])):,} | {len(set(data['tid'][keep])):,} |")
    output.extend(["", "| Day | Use | Rows | Labeled attacks | Attack share | Exact texts | Groups | First seen | Absent from training |",
                   "|---|---|---:|---:|---:|---:|---:|---:|---:|"])
    seen = set()
    for date in np.unique(day):
        keep = day == date
        groups = set(group[keep])
        total, positive = keep.sum(), y[keep].sum()
        use = "train / validation" if date == "2020-07-18" else part[keep][0]
        output.append(f"| {date} | {use} | {total:,} | {positive:,} | {positive/total:.4%} | "
                      f"{len(set(data['tid'][keep])):,} | {len(groups):,} | {len(groups - seen):,} | "
                      f"{len(set(group[keep & new])):,} |")
        seen.update(groups)
    output.extend(["", "First seen counts groups absent on all earlier calendar dates. "
                   "A test group is new if it never appeared in training, even if it appeared during validation.",
                   "", "An exact text keeps digits. Grouping replaces each digit with zero. "
                   "July 29 repeats a small number of requests many times. Report both per-row and "
                   "per-distinct-text false alarms. November is excluded.",
                   "", "Run `python model/get_data.py` then `python model/split.py` from the repository root."])
    report = "\n".join(output) + "\n"
    (ROOT / "results/split.md").write_text(report, encoding="utf-8", newline="\n")
    print(report)


if __name__ == "__main__":
    describe(*load_rows())
