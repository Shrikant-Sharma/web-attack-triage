"""Measure the model as the Worker runs it, on websites, attacks and days that training never saw."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
import random
import re
from urllib.parse import quote
import zipfile

import numpy as np
import yaml

from attacks import ordinary, ordinary_values, plant
from get_data import DATA, LAST_DAYS, ROOT, SEEN_DAYS, read_archive
from patterns import pattern_score
from request_text import from_csic, from_log, scored_text
from score import WORKERS, load_model, worst_all
import sites
from stats_triage import summarize
from train import load_rows

DRAWS, SEED = 500, 2026
PLANTED = 1500  # requests for each kind of foreign attack
VALUES = 20000  # requests with an ordinary value put into them
GOTESTWAF_DIGEST = "a7050e5cfe4d39daa62ee1eb62d42e10cda588a97152b44e34b0a9bcda2b3f16"
KINDS = {"cmdexe": "Commands", "log4shell": "Log4Shell", "shellshock": "Shellshock", "sqli": "SQL injection",
         "traversal": "Path traversal", "xss": "Script injection", "xxe": "XML entities"}


def as_text(value):
    """The same steps as in scored_text, so that only the place differs."""
    return scored_text("/?p=" + value)[4:]


def openappsec():
    """Strings of the openappsec test collection. Looked at while the training strings were chosen, never trained on."""
    with zipfile.ZipFile(DATA / "malicious.zip") as archive:
        for kind, name in KINDS.items():
            requests = json.loads(archive.read(f"Malicious/{kind}.json"))
            found = {as_text(r["url"].partition("p=")[2]) for r in requests if r["method"] == "GET"}
            yield name, sorted(found - {""})


def gotestwaf():
    """Wallarm's GoTestWAF (MIT): attack strings by type, and ordinary sentences that read like attacks."""
    attacks, sentences = defaultdict(set), set()
    # Left out: strings padded to 8 KB and more, and cases that are about another protocol.
    pattern = r"/testcases/(?:owasp|community|false-pos)/(?!community-\d+kb)[^/]+\.yml$"
    for name, content in read_archive("gotestwaf.zip", pattern, GOTESTWAF_DIGEST).items():
        # Go reads \' inside double quotes, Python's reader does not.
        case = yaml.safe_load(re.sub(rb'^ *- ".*$', lambda m: m[0].replace(b"\\'", b"'"), content, flags=re.M))
        strings = {as_text(quote(text)) for text in case.get("payload") or [] if isinstance(text, str)} - {""}
        if "false-pos" in name:
            sentences |= strings
        else:
            attacks[case["type"]] |= strings
    return {kind: sorted(found) for kind, found in sorted(attacks.items()) if found}, sorted(sentences)


def ecml():
    """ECML/PKDD 2007 challenge: generated requests of random words, one class each."""
    content = (DATA / "xml_test.txt").read_text(encoding="latin-1")
    found = defaultdict(list)
    for block in re.split(r"^Start - Id: \d+\n", content, flags=re.M)[1:]:
        kind, _, request = block.partition("\n")
        first, _, rest = re.sub(r"\nEnd - Id: \d+\s*$", "", request).partition("\n")
        fields, _, body = rest.partition("\n\n")
        pairs = (line.partition(":") for line in fields.splitlines())
        target = re.sub(r" HTTP/[\d.]+$", "", first).partition(" ")[2]
        found[kind.removeprefix("class: ").strip()].append(
            scored_text(target, [(k, v.strip()) for k, colon, v in pairs if colon], body.strip()))
    return found


def share(flags, groups=None):
    """12 / 1,000 · 1.20% [0.80%, 1.70%], with an interval from whole groups."""
    flags = np.asarray(flags)
    text = f"{flags.sum():,} / {len(flags):,} · {flags.mean():.2%}"
    if groups is not None:
        _, low, high, _ = summarize(np.zeros(len(flags)), flags, groups, [0.5], DRAWS, SEED)[2]
        text += f" [{low:.2%}, {high:.2%}]"
    return text


ATTACK, EITHER, SIGNS = "“attack”", "“attack” or “likely attack”", "One of 25 textbook signs"


class Report:
    def __init__(self, pool):
        self.model, self.pool, self.lines, self.short = load_model(), pool, [], []
        self.rng = random.Random(SEED)
        self.sites, self.ordinary = map(list, zip(*sites.load("test")))

    def add(self, *lines):
        self.lines += [line for text in lines for line in ("", text)]

    def table(self, head, rows):
        self.add("| " + " | ".join(head) + " |")
        self.lines += ["|---" + "|---:" * (len(head) - 1) + "|", *("| " + " | ".join(row) + " |" for row in rows)]

    def score(self, texts):
        return worst_all(texts, self.model, self.pool)[0]

    def flags(self, texts):
        """Above the first line, above the second, and the simple rule for comparison."""
        margins = self.score(texts)
        signs = np.array(list(self.pool.map(pattern_score, texts, chunksize=2000))) > 0
        return [margins > self.model.cuts[0], margins > self.model.cuts[1], signs]

    def row(self, name, texts, groups=None, short=None):
        found = self.flags(texts)
        if short:
            self.short.append([short, *(f"{flags.mean():.2%}" if flags.mean() < 0.02 else f"{flags.mean():.0%}" for flags in found)])
        return [name, *(share(flags, groups) for flags in found)]

    def planted(self, strings, times):
        """Each string in ordinary requests of websites that training never saw. A string that lands in a
        header value without an odd sign is left out, as the page leaves it out, and so counts as missed."""
        return [plant(self.rng.choice(self.ordinary), string, self.rng) for string in strings for _ in range(times)]

    def ordinary_requests(self):
        self.add("## Ordinary requests flagged by mistake",
                 f"Recorded by the openappsec project while people used real websites. {len(self.ordinary):,} different "
                 f"requests of {len(set(self.sites))} websites, at most {sites.LIMIT} for each website. Brackets are 95% "
                 f"intervals from {DRAWS} draws of whole websites. These websites were in neither training nor the choice of the "
                 "lines, but this number was watched while the model was built.")
        known = {text for _, text in sites.load("train")}
        fresh = [(site, text) for site, text in zip(self.sites, self.ordinary) if text not in known]
        self.table(("Requests", ATTACK, EITHER, SIGNS), [
            self.row("Websites the model never saw", self.ordinary, self.sites,
                     f"Ordinary requests of {len(set(self.sites))} websites, flagged by mistake"),
            self.row("Of these, text that no training website has", [text for _, text in fresh], [site for site, _ in fresh])])
        values = ordinary_values(sites.load("test"))
        drawn = [ordinary(self.rng.choice(self.ordinary), values, self.rng)[0] for _ in range(VALUES)]
        self.add("**Ordinary values in the places where the attack strings below go.** The attack strings are put into a query "
                 "value, the path, a form field or a header, often with other fields around them. The same is done here with "
                 f"values that visitors of these websites sent. {VALUES:,} requests. If the places and not the strings raised "
                 "the alarm, it would show here.")
        self.table(("Requests", ATTACK, EITHER, SIGNS), [self.row(
            "With an ordinary value put in", drawn, None, "The same requests with an ordinary value put in, flagged by mistake")])

    def last_look(self):
        attacks, sentences = gotestwaf()
        self.add("## Kept for last",
                 "No choice was made with these numbers, but they are no longer unseen. They were first looked at when an "
                 "earlier version was settled. After that the list of probe addresses was cut shorter, to keep complete attack "
                 "addresses out of the repository, and a review of the code led to a change in the training examples (see "
                 "[the decisions](../DECISIONS.md)). Each time everything was run again.",
                 "**GoTestWAF** (Wallarm) tests firewalls with attack strings and with ordinary sentences that read like "
                 "attacks. Each string and each sentence is put into 20 ordinary requests of websites that training never saw. "
                 "Brackets come from draws of whole strings. The combined row counts a string that stands under two types "
                 "once and uses a second random draw of ordinary requests, so its counts differ from the sum of the rows "
                 "above. In all these tables the strings are put into text that is already decoded, so they test the scorer "
                 "and not the reading of a raw request.")
        rows = []
        every = sorted(set(sum(attacks.values(), [])))
        for name, strings, short in [
                *((kind, found, None) for kind, found in attacks.items()),
                ("**All attack strings**", every, f"{len(every)} attack strings of GoTestWAF"),
                ("**Ordinary sentences**", sentences, f"{len(sentences)} sentences of GoTestWAF that read like attacks, flagged by mistake")]:
            texts = self.planted(strings, 20)
            groups = np.repeat(np.arange(len(strings)), 20)
            rows.append([name, str(len(strings)), *self.row(name, texts, groups, short)[1:]])
        self.table(("Strings", "Number", ATTACK, EITHER, SIGNS), rows)
        self.add("**ECML/PKDD 2007** is a contest set. Its requests, the valid ones too, are generated from random letters "
                 "and signs, unlike anything a browser sends.")
        self.table(("Class", ATTACK, EITHER, SIGNS), [self.row(kind, texts) for kind, texts in sorted(ecml().items())])
        self.log(LAST_DAYS, "**A server log of 2026.** secrepo.com publishes its own access log. The 9th and the 22nd of each "
                            "month, nothing left out and nothing labeled. The site offers security data and is probed often.")

    def log(self, days, text):
        found = read_log(days)
        self.add(text)
        self.table(("Requests", ATTACK, EITHER, SIGNS),
                   [self.row("Every request", found), self.row("Different texts", sorted(set(found)))])

    def seen_before(self):
        self.add("## Looked at while the model was built",
                 "Never trained on, but these numbers helped to choose between versions. They flatter the model a little.",
                 "**Attack strings of the openappsec collection.** For each kind, "
                 f"{PLANTED:,} are drawn and put into ordinary requests of websites that training never saw: into a query "
                 "value, the path, a form field or a header.")
        rows, margins, lengths, every = [], [], [], []
        for kind, strings in openappsec():
            drawn = [self.rng.choice(strings) for _ in range(PLANTED)]
            hosts = [self.rng.choice(self.ordinary) for _ in drawn]
            texts = [plant(host, string, self.rng) for host, string in zip(hosts, drawn)]
            rows.append([kind, f"{len(strings):,}", *self.row(kind, texts, drawn)[1:]])
            margins.append(self.score(texts))
            lengths += map(len, hosts)
            every += texts
        margins, lengths = np.concatenate(margins), np.array(lengths)
        self.table(("Kind", "Strings", ATTACK, EITHER, SIGNS), rows)
        self.row("", every, None, "Attack strings of the openappsec collection, seven kinds counted the same")
        self.add(f"Each kind counted the same: {(margins > self.model.cuts[0]).mean():.1%} are found as {ATTACK}, "
                 f"{(margins > self.model.cuts[1]).mean():.1%} as {EITHER}. A long request does not hide the string, "
                 "because the worst 60 characters count. The page itself takes requests of up to 4,000 characters and calls "
                 "longer ones unreadable:")
        self.table(("Characters in the ordinary request", "Requests", ATTACK, EITHER),
                   [[f"{low:,} to {high - 1:,}", f"{keep.sum():,}", *(f"{(margins[keep] > cut).mean():.1%}" for cut in self.model.cuts[:2])]
                    for low, high in ((0, 60), (60, 150), (150, 500), (500, 1500), (1500, 4001))
                    for keep in [(lengths >= low) & (lengths < high)]])
        self.scanned_site()
        self.add("**CSIC 2010** is a made-up shop with generated traffic. Many of its “anomalous” requests only have a "
                 "changed parameter name or an odd value, not an attack string.")
        self.table(("Requests", ATTACK, EITHER, SIGNS), [
            self.row(name, list(from_csic((DATA / f"{name}TrafficTest.txt").read_text(encoding="latin-1"))))
            for name in ("normal", "anomalous")])
        self.log(SEEN_DAYS, "**The same server log**, the 1st and the 15th of each month.")

    def scanned_site(self):
        texts, rows = load_rows()
        test = rows["part"] == "test"
        harmless = {texts[i] for i in rows["tid"][~rows["y"]]}
        kinds = defaultdict(int)
        for tid, y, mask in zip(rows["tid"][test], rows["y"][test], rows["mask"][test]):
            kinds[tid, y] |= int(mask)
        attacks = {texts[tid]: mask for (tid, y), mask in kinds.items() if y and texts[tid] not in harmless}
        twins = sum(1 for tid, y in kinds if y) - len(attacks)
        # Score duplicate harmless texts once, then restore their original frequencies.
        ids, inverse = np.unique(rows["tid"][test & ~rows["y"]], return_inverse=True)
        flags = self.flags([texts[i] for i in ids])
        fresh = ~np.isin(ids, rows["tid"][(rows["part"] == "train") & ~rows["y"]])
        found = [["Harmless, per request", *(share(f[inverse]) for f in flags)],
                 ["Harmless, per distinct text", *(share(f) for f in flags)],
                 ["Harmless, text that training never had, per request", *(share(f[inverse][fresh[inverse]]) for f in flags)],
                 ["Harmless, text that training never had, per distinct text", *(share(f[fresh]) for f in flags)],
                 self.row("Attacks", list(attacks))]
        for bit, kind in enumerate(rows["kinds"]):
            some = [text for text, mask in attacks.items() if mask >> bit & 1]
            if len(some) >= 50:
                found.append(self.row("Attacks: " + kind[3:].strip(" -").lower(), some))
        self.add("**The scanned site on later days.** SR-BH 2020, July 19 to 29. Harmless requests are counted both ways. Each distinct attack text counts once. A scan also fetches "
                 "pages, pictures and style sheets, and the collection labels those as attacks too. No model can find them in "
                 f"the text. {twins:,} more are left out here, because a request labeled harmless reads exactly the same. "
                 f"{(~fresh[inverse]).sum():,} of the {len(inverse):,} harmless requests repeat a text that training had, so "
                 "the first row says little about new ones.")
        self.table(("Requests", ATTACK, EITHER, SIGNS), found)

    def language_model(self):
        """Llama's saved answers for 200 requests, next to the model's."""
        texts, rows = load_rows()
        place = {int(record): i for i, record in enumerate(rows["record"])}
        lines = (DATA / "llama_answers.jsonl").read_text(encoding="utf-8").splitlines()
        answers = {e["record"]: e["risk"] for e in map(json.loads, lines) if e["status"] == "done" and e["risk"] is not None}
        chosen = [place[record] for record in answers]
        y, risk = rows["y"][chosen], np.array(list(answers.values()))
        attack, either, signs = self.flags([texts[i] for i in rows["tid"][chosen]])
        self.add("## Next to a language model",
                 f"{len(answers)} requests of the scanned site, drawn at random from its later days, {y.sum()} of them labeled "
                 "as attacks. On December 27, 2026, Llama 3.3 70B on Workers AI saw each whole request, headers included and "
                 "secrets masked, and gave a risk from 0 to 100. Above 50 counts as an attack.")
        self.table(("Method", f"Found of {y.sum()}", f"Flagged by mistake of {(~y).sum()}"),
                   [[name, str((flags & y).sum()), str((flags & ~y).sum())] for name, flags in
                    ((f"Model, {ATTACK}", attack), ("Llama 3.3 70B", risk > 50), (SIGNS, signs))])
        self.add("Most of the attacks that every method misses are pages, pictures and style sheets that the scanner fetched on "
                 "its way. A sample this small cannot measure false alarms of 1 in 1,000.")


def read_log(days):
    found = []
    for name in days:
        with gzip.open(DATA / "secrepo" / name, "rt", encoding="utf-8", errors="replace") as stream:
            found += from_log(stream)
    return found


def main(pool):
    report = Report(pool)
    report.lines = ["# Results"]
    report.add("Every number comes from the rounded weights that run in the Worker. The three lines were set on "
               f"{len(sites.load('validation')):,} ordinary requests of websites that are neither in training nor below. "
               "At most 1 in 1,000 of those may be “attack”, and at most 1 in 100 “attack” or “likely attack”.")
    report.ordinary_requests()
    report.last_look()
    report.seen_before()
    if (DATA / "llama_answers.jsonl").exists():
        report.language_model()
    (ROOT / "results/model.md").write_text("\n".join(report.lines) + "\n", encoding="utf-8", newline="\n")
    # The short table of the README.
    report.lines = []
    report.table(("Never in training", ATTACK, EITHER, SIGNS), report.short)
    (ROOT / "results/summary.md").write_text("\n".join(report.lines[1:]) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(report.lines[1:]))


if __name__ == "__main__":
    with ProcessPoolExecutor(WORKERS) as workers:
        main(workers)
