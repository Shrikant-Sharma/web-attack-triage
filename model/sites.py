"""Ordinary requests: recordings of people using real websites, split by website, and a server log."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import random
import re
import zipfile

from get_data import DATA
from request_text import from_log, group_key, scored_text
from score import WORKERS

LIMIT = 300  # requests kept for each website, so that a few large ones do not speak for all
SEED = 7
SECOND_LEVEL = {"co", "com", "net", "org", "gov", "ac", "edu", "gob", "or", "ne", "go"}
PROBE = re.compile(r"wp-|admin|\.php|fckeditor|cgi|['\"<>|`$\\{}]|\.\./|\.xml/")


def website(host):
    """example.co.uk for www.shop.example.co.uk, close enough to keep one owner's hosts together."""
    host = (host or "").split(":")[0].lower().strip(".")
    labels = host.split(".")
    if len(labels) <= 2 or re.fullmatch(r"[\d.]+", host):
        return host
    return ".".join(labels[-3 if len(labels[-1]) == 2 and labels[-2] in SECOND_LEVEL else -2:])


def part_of(site):
    value = int(hashlib.sha256(("2026" + site).encode()).hexdigest()[:8], 16) % 100
    return "train" if value < 60 else "validation" if value < 80 else "test"


def read_recording(name):
    with zipfile.ZipFile(DATA / "legitimate.zip") as archive:
        requests = json.loads(archive.read(name))
    found = {}
    for request in requests:
        target, body = request.get("url") or "/", request.get("data") or ""
        if len(target) + len(body) > 6000:
            continue
        headers = [(name, str(value)) for name, value in (request.get("headers") or {}).items()]
        site = website(next((v for k, v in headers if k.lower() == "host"), ""))
        text = scored_text(target, headers, body)
        found.setdefault((site, group_key(text)), text)
    return len(requests), found


def main():
    with zipfile.ZipFile(DATA / "legitimate.zip") as archive:
        names = [n for n in archive.namelist() if n.endswith(".json")]
    total, texts = 0, {}
    with ProcessPoolExecutor(WORKERS) as pool:
        for count, found in pool.map(read_recording, names, chunksize=4):
            total += count
            for key, text in found.items():
                texts.setdefault(key, text)
    sites = {}
    for (site, _), text in texts.items():
        sites.setdefault(site, []).append(text)
    rng = random.Random(SEED)
    with (DATA / "sites.jsonl").open("w", encoding="utf-8", newline="\n") as out:
        for site in sorted(sites):
            kept = sorted(sites[site])
            if len(kept) > LIMIT:
                kept = rng.sample(kept, LIMIT)
            for text in kept:
                print(json.dumps([part_of(site), site, text], ensure_ascii=False), file=out)
    print(f"{total:,} recorded requests, {len(texts):,} different ones on {len(sites):,} websites")


def load(part):
    """[(website, text)] of one part. No website is in two parts."""
    with (DATA / "sites.jsonl").open(encoding="utf-8") as stream:
        rows = map(json.loads, stream)
        return [(site, text) for name, site, text in rows if name == part]


def log_lines():
    """The ordinary requests of semicomplete.com's published log. Probes are left out by a short list of signs."""
    with (DATA / "apache_logs.txt").open(encoding="utf-8", errors="replace") as stream:
        return sorted({text for text in from_log(stream) if not PROBE.search(text)})


if __name__ == "__main__":
    main()
