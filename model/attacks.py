"""Attack strings, and the places in an ordinary request where a stranger can put them."""
from collections import defaultdict
import csv
from pathlib import Path
import re

import yaml

from get_data import DATA, read_archive
from request_text import ODD, group_key, scored_text

CRS_FILES = (r"/tests/regression/tests/REQUEST-(?:921|930|932|933|934|941|942|944)-[^/]+/[^/]+\.yaml$"
             r"|/rules/(?:restricted-files|lfi-os-files)\.data$")
CRS_DIGEST = "9c0a11d1c148910f65336af7dba7c93f6df1b7b961e2cc5a3e642777c645018b"
# Shares of the training attacks, by source. The numbers are chapters of the rule set.
SHARES = {"scanner": 40, "sqli": 20, "xss": 20, "cmdi": 10, "path-traversal": 10, "files": 25, "probes": 8,
          "921": 3, "930": 6, "932": 6, "933": 6, "934": 6, "941": 6, "942": 6, "944": 6}
NAMES = ("id", "q", "page", "name", "file", "url", "search", "user", "cat", "item", "lang", "path", "p",
         "query", "ref", "view", "action", "token", "sort", "type", "f", "doc", "template", "include")
SIGN = re.compile(r"""['"<>|;`$(){}\[\]\\!%␤]|://|\.\.[/\\]|/etc/""")
SYSTEM = re.compile(r"^\.|(?:^|/)(?:etc|proc|sys|root|var|home)/|passwd|wp-config|id_[rd]sa|web-inf|(?:boot|win)\.ini")
# Names of the scanners' list that an ordinary website hardly has.
SECRET = re.compile(r"(?:^|/)\.|passwd|wp-config|id_[rd]sa|id_ed25519|~$|phpinfo|phpmyadmin|adminer|shell|actuator|"
                    r"\.(?:bak|old|sql|swp|save|orig|env|inc|pem|key|sqlite\d?|dump|dist|tfstate)\b|composer\.|"
                    r"(?:web|app)\.config|config[\w.]*\.(?:php|ya?ml|json|ini|inc)|(?:setup|install)\.php")


def scanner(texts, rows, places=5):
    """Lift the scanner's strings out of the training attacks. It put the same few strings into every page
    of one site: cut the longest start and the longest end that a harmless request of that site also has,
    and keep what is left when it was put into at least five different places."""
    train = rows["part"] == "train"
    pages = sorted({texts[i] for i in rows["tid"][train & ~rows["y"]]})
    harmless = {group_key(text) for text in pages}
    starts = {text[:i] for text in harmless for i in range(len(text) + 1)}
    ends = {text[i:] for text in harmless for i in range(len(text) + 1)}
    seen, example = defaultdict(set), {}
    for i in sorted(set(rows["tid"][train & rows["y"]].tolist())):
        text = texts[i]
        same = group_key(text)
        a, b = 0, len(same)
        while a < len(same) and same[:a + 1] in starts:
            a += 1
        while b > a and same[b - 1:] in ends:
            b -= 1
        if a < b:
            seen[same[a:b]].add((same[:a], same[b:]))
            example.setdefault(same[a:b], text[a:b])
    kept = set()
    for key, spots in seen.items():
        text = re.sub(r"^ ?mozilla/5\.0 \(x11[^)]*\) gecko/\d+ firefox/[\d.]+", "", example[key])
        # A link to another site looks like any link, and a login form is no attack string.
        if (len(spots) >= places and len(text) >= 4 and SIGN.search(text) or ".git/" in text or ".svn/" in text) \
                and not re.search(r"google|username=|logout|redirect_to", text):
            kept.add(text)
    return sorted(kept), pages


def crs():
    """The OWASP Core Rule Set's own attack tests, rule by rule, and its lists of sensitive files (Apache 2.0)."""
    rules, files = defaultdict(list), set()
    for name, content in read_archive("crs.zip", CRS_FILES, CRS_DIGEST).items():
        if name.endswith(".data"):
            lines = content.decode().lower().split("\n")
            files.update(line.strip().lstrip("/") for line in lines if SYSTEM.search(line.strip()))
            continue
        chapter, found = re.search(r"REQUEST-(\d+)", name)[1], set()
        for test in (yaml.safe_load(content) or {}).get("tests") or []:
            for stage in test.get("stages") or []:
                given, log = stage.get("input") or {}, (stage.get("output") or {}).get("log") or {}
                if log.get("expect_ids") and not given.get("encoded_request"):
                    headers = [(str(k), str(v)) for k, v in (given.get("headers") or {}).items()]
                    found.update(pieces(scored_text(str(given.get("uri") or "/"), headers, str(given.get("data") or ""))))
        if chapter == "921":  # of the protocol attacks, only a smuggled line break can be seen here
            found = {text for text in found if "␤" in text}
        if found:
            rules[chapter].append(sorted(found))
    return rules, files


def pieces(text):
    """The path and each value of a test request, when they hold a sign of an attack."""
    path, rest = re.match(r"([^? ]*)(.*)", text, re.S).groups()
    if SIGN.search(path):
        yield path.lstrip("/")[:300]
    for part in re.split(r"[&?]| (?=[\w\[\].-]+=)", rest):
        name, equals, value = part.partition("=")
        for piece in ((value if equals else part).strip(), name if equals else ""):
            if len(piece) >= 4 and SIGN.search(piece):
                yield piece[:400]


def read_lines(path):
    lines = (line.strip().lower() for line in path.read_text(encoding="utf-8").splitlines())
    return [line for line in lines if len(line) > 2 and line[0] != "#"]


def collect(texts, rows):
    """For each source a list of groups. A group is drawn first, then a string of it, so that every rule counts the same."""
    found, pages = scanner(texts, rows)
    groups, files = crs()
    groups["scanner"] = [found]
    files.update(name.lstrip("/") for name in read_lines(DATA / "quickhits.txt") if SECRET.search(name))
    groups["files"] = [sorted(files)]
    groups["probes"] = [read_lines(Path(__file__).with_name("probes.txt"))]
    # Values made with sqlmap, XSSYA, Vega and FuzzDB, from HttpParamsDataset (MIT).
    values = defaultdict(set)
    with (DATA / "payload_full.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            text = row["payload"].lower().replace("+", " ")
            if not re.match(r"/?a{20}", text):
                values[row["attack_type"]].add(text)
    groups.update({kind: [sorted(values[kind])] for kind in ("sqli", "xss", "cmdi", "path-traversal")})
    return {kind: groups[kind] for kind in SHARES}, pages


SLASHES = ("/", "\\", "//", "\\/", "/./", "��", "%u2215", "%u2216", "%c0%af", "0x2f", "\\\\")
DOTS = ("..", "..", "..", "....", "��", "����", "%uff0e%uff0e", ".\0.", "..;")
SPACES = ("/**/", "$ifs", "${ifs}", "$ifs$9", "%20", "%09", "%a0")
LOOKUPS = ("${{lower:{}}}", "${{upper:{}}}", "${{::-{}}}", "${{env:x:-{}}}")


def respell(string, rng):
    """Attackers spell a string in other ways to slip past simple rules, so training has to show some of them."""
    if "jndi:" in string:
        form = rng.choice(LOOKUPS)
        return re.sub("jndi|ldaps?|rmi|dns",
                      lambda m: "".join(form.format(c) if rng.random() < 0.5 else c for c in m[0]), string)
    if re.search(r"\.\.[/\\]", string):
        dots, slash = rng.choice(DOTS), rng.choice(SLASHES)
        if rng.random() < 0.5:
            return re.sub(r"\.\.[/\\]+", lambda m: dots + slash, string)
        return re.sub(r"[/\\]+", lambda m: slash, string.replace("..", dots))
    if " " in string.strip():
        return string.replace(" ", rng.choice(SPACES))
    return string


def plant(request, string, rng):
    """Put an attack string into an ordinary request: a query value, the path, a form field or a header."""
    space = request.find(" ")
    end = space if space >= 0 else len(request)
    head, tail = request[:end], request[end:]
    path, question, query = head.partition("?")
    spot = rng.random()
    if spot < 0.45:
        if not question:
            return f"{head}?{rng.choice(NAMES)}={rng.choice(('', '1', 'a', 'test'))}{string}{tail}"
        fields = query.split("&")
        i = rng.randrange(len(fields))
        name, _, value = fields[i].partition("=")
        fields[i] = f"{name}={value if rng.random() < 0.5 else ''}{string}"
        return f"{path}?{'&'.join(fields)}{tail}"
    if spot < 0.70:
        parts = path.split("/")
        i = rng.randrange(1, len(parts)) if len(parts) > 1 else 0
        way = rng.random()
        if way < 0.4:
            parts[i] += string
        elif way < 0.8:
            parts[i] = string
        else:
            parts.insert(i, string)
        return "/".join(parts) + question + query + tail
    if spot < 0.90:
        values = ("1", "on", "test", "2020", "name@example.com", "save", "red shoes", "")
        form = [f"{rng.choice(NAMES)}={rng.choice(values)}" for _ in range(rng.randrange(5))]
        form.insert(rng.randrange(len(form) + 1), f"{rng.choice(NAMES)}={rng.choice(('', '1', 'a'))}{string}")
        return f"{head} {'&'.join(form)}"
    value = f"{rng.choice(('', 'mozilla/5.0 (x11; linux x86_64) ', 'http://', '1'))}{string}"
    return f"{head} {value}" if ODD.search(value) else head  # a header value without an odd sign is never read


def put(request, string, rng):
    """Plant a string where it is read."""
    text = plant(request, string, rng)
    while string not in text:
        text = plant(request, string, rng)
    return text


def ordinary_values(rows):
    """For each website the values that its visitors sent in an address."""
    values = defaultdict(set)
    for site, text in rows:
        for field in text.partition("?")[2].split("&"):
            # The body follows the address after a space.
            value = re.split(r" (?=[\[{]|[^ =]+=)", field.partition("=")[2])[0]
            if 0 < len(value) <= 400:
                values[site].add(value)
    return [sorted(found) for _, found in sorted(values.items())]


def ordinary(request, values, rng):
    """The same request with an ordinary value where an attack string would stand, and the value."""
    value = rng.choice(rng.choice(values))
    return put(request, value, rng), value


def plant_file(request, name, rng):
    """Ask for a sensitive file next to an ordinary one."""
    path = re.split(r"[? ]", request)[0]
    if rng.random() < 0.25:
        field = rng.choice(("file", "path", "page", "f", "doc", "template", "include"))
        return f"{path}?{field}={rng.choice(('', '/', '../', '../../../'))}{name}"
    folders = [part for part in path.split("/") if part][:rng.choice((0, 0, 0, 1, 1, 2))]
    ending = ("", "", "", ".bak", ".old", "~", ".txt") if name[-1] != "/" else ("", "config", "head", "credentials", "index")
    return "/" + "/".join([*folders, name]) + rng.choice(ending)


def attack(request, groups, rng):
    """An ordinary request with one attack string in it, and the string."""
    kind = rng.choices(list(SHARES), SHARES.values())[0]
    string = rng.choice(rng.choice(groups[kind]))
    if kind == "files":
        return plant_file(request, string, rng), string
    if kind == "probes":  # as a scanner sends it, at the root or in a folder
        folder = rng.choice(("", "", "", "", "/" + request.split("/")[1] if request.count("/") > 1 else ""))
        return f"{folder}/{string}", string
    if rng.random() < 0.3:
        string = respell(string, rng)
    return put(request, string, rng), string
