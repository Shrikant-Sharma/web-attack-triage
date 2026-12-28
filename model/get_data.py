"""Fetch the corrected edition only, and the two public CSIC test files."""
import csv
import hashlib
from pathlib import Path
import re
import shutil
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SR = "data_capec_multilabel_fix.csv"
CSIC = "https://raw.githubusercontent.com/msudol/Web-Application-Attack-Datasets/master/OriginalDataSets/csic_2010/"
HF = "https://huggingface.co/datasets/mattebit/SR-BH2020-fix/resolve/main/"
FILES = {
    SR: (HF, 907815, "211d386cebc715613b070c82b3aad2b47eabcf7a7babffddc2240765cc59b99c"),
    "normalTrafficTest.txt": (CSIC, 36000, "f05dfc312d5d14fd1ed8371de27a9e4deab3dc09265f5d7f9df2643df8385089"),
    "anomalousTrafficTest.txt": (CSIC, 25065, "12fa4f0d496ceb859bb2652abf7f0f0ed8c59e1d9ce501b8a9a0ef38a625c046"),
}
START = re.compile(r"^[A-Z]+ https?://\S+ HTTP/1\.[01]$", re.M)
csv.field_size_limit(16 * 1024**2)


def fetch(name):
    base, expected, digest = FILES[name]
    path = DATA / name
    source = path
    if not path.exists():
        print("Downloading", name)
        source = path.with_suffix(".part")
        with urllib.request.urlopen(base + name, timeout=120) as response, source.open("wb") as out:
            shutil.copyfileobj(response, out, 1024**2)
    with source.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Unexpected checksum for {name}")
    if name == SR:
        with source.open(encoding="utf-8", newline="") as stream:
            reader = csv.reader(stream)
            columns = next(reader)
            print(columns)
            count = sum(1 for row in reader if row)
    else:
        count = len(START.findall(source.read_text(encoding="latin1")))
    print(name, count)
    if count != expected:
        raise ValueError(f"Expected {expected} rows in {name}")
    if source != path:
        source.replace(path)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for filename in FILES:
        fetch(filename)
