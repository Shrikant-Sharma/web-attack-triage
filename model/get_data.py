"""Fetch the public collections. Nothing of them is committed."""
import csv
import hashlib
from pathlib import Path
import re
import shutil
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SR = "data_capec_multilabel_fix.csv"
RAW = "https://raw.githubusercontent.com/"
ATTACKS = RAW + "msudol/Web-Application-Attack-Datasets/424c6e1c1951570473d9d6c0227eaaac6fdd6d02/OriginalDataSets/"
WAF = "https://downloads.openappsec.io/waf-comparison-project/"
CRS = "f6d2825d3195a7498a22e1e6f78e42d2fc143a1c"
GOTESTWAF = "5daeba073823a57e79ba922beef0c2d92a8dd776"
FILES = {
    # name: (address, SHA-256)
    SR: ("https://huggingface.co/datasets/mattebit/SR-BH2020-fix/resolve/main/" + SR,
         "211d386cebc715613b070c82b3aad2b47eabcf7a7babffddc2240765cc59b99c"),
    "normalTrafficTest.txt": (ATTACKS + "csic_2010/normalTrafficTest.txt",
                              "f05dfc312d5d14fd1ed8371de27a9e4deab3dc09265f5d7f9df2643df8385089"),
    "anomalousTrafficTest.txt": (ATTACKS + "csic_2010/anomalousTrafficTest.txt",
                                 "12fa4f0d496ceb859bb2652abf7f0f0ed8c59e1d9ce501b8a9a0ef38a625c046"),
    "legitimate.zip": (WAF + "legitimate.zip",
                       "58faee18c54229759287a574f6f8cb1e3b951fa135e403ea9a679d2b18efd778"),
    "malicious.zip": (WAF + "malicious.zip",
                      "131314e5c13b07ec686e6b16b8010008063d977b5ff8eb552819c138c00b7b2b"),
    "payload_full.csv": (RAW + "Morzeux/HttpParamsDataset/926670a710283f87c05b554680facf3f9530548c/payload_full.csv",
                         "a4e62ba13435ad3dd583c5790db2175629020fc41c56e1b26baa02a9ae45f03d"),
    "apache_logs.txt": (RAW + "elastic/examples/6d86454ebb7a850bcd7e80abe86fe683370018a6/"
                        "Common%20Data%20Formats/apache_logs/apache_logs",
                        "f15c31e905f86c7b4b6ab44aee74d0a2086dce89f010187d983edea7ef0364ef"),
    "quickhits.txt": (RAW + "danielmiessler/SecLists/9d4bac77227046b9dfb13f9caa4e5f0f96377e09/Discovery/Web-Content/quickhits.txt",
                      "215bacfe96db21647fd18a762be51047901b16adb86a25d4a82c7c0dcd0c39ed"),
    "xml_test.txt": (ATTACKS + "ecml_pkdd/dataset_ecml_pkdd_train_test/xml_test.txt",
                     "f1b79ffbe51b271a55545fb4caf1f4edd97e3514a835ade64f875245a9bb4116"),
    # GitHub packs these two on request, so read_archive checks the files inside instead.
    "crs.zip": (f"https://codeload.github.com/coreruleset/coreruleset/zip/{CRS}", None),
    "gotestwaf.zip": (f"https://codeload.github.com/wallarm/gotestwaf/zip/{GOTESTWAF}", None),
}
# Four days of each month of 2026 from a public site that publishes its own access log.
# The first two were looked at while the model was built, the other two only at the end.
SEEN_DAYS, LAST_DAYS = ([f"access.log.2026-{month:02}-{day}.gz" for month in range(1, 13) for day in days]
                        for days in (("01", "15"), ("09", "22")))
LOG_DIGEST = "dada989944b9991a631f0d8d25de2851165898e35a10d5f90bf482d5659c8124"
csv.field_size_limit(16 * 1024**2)


def fetch(path, url, digest=None):
    if not path.exists():
        print("Downloading", path.name, flush=True)
        part = path.with_name(path.name + ".part")
        with urllib.request.urlopen(url, timeout=120) as response, part.open("wb") as out:
            shutil.copyfileobj(response, out, 1024**2)
        part.replace(path)
    if digest:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected checksum for {path.name}")


def read_archive(name, pattern, expected):
    """The matching files of a GitHub archive, after one checksum over all of them."""
    found, digest = {}, hashlib.sha256()
    with zipfile.ZipFile(DATA / name) as archive:
        for path in sorted(p for p in archive.namelist() if re.search(pattern, p)):
            found[path] = archive.read(path)
            digest.update(path.split("/", 1)[1].encode() + b"\0" + found[path])
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected files in {name}: {digest.hexdigest()}")
    return found


if __name__ == "__main__":
    (DATA / "secrepo").mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in FILES.items():
        fetch(DATA / name, url, digest)
    for name in SEEN_DAYS + LAST_DAYS:
        fetch(DATA / "secrepo" / name, "https://www.secrepo.com/self.logs/" + name)
    logs = hashlib.sha256(b"".join((DATA / "secrepo" / name).read_bytes() for name in SEEN_DAYS + LAST_DAYS))
    if logs.hexdigest() != LOG_DIGEST:
        raise ValueError(f"Unexpected server logs: {logs.hexdigest()}")
    print("Ready", sum(1 for _ in DATA.iterdir()), "entries in data/")
