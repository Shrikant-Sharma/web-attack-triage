"""Make every file in results/ again. The first run downloads about 1.7 GB into data/.

results/injection.md is not among them, because its check asks a language model (see docs/triage.md).
"""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
NPM = "npm.cmd" if os.name == "nt" else "npm"


def run(*command, folder=ROOT, **settings):
    print(">", *command, flush=True)
    subprocess.run(command, cwd=folder, env={**os.environ, **settings}, check=True)


for step in ("get_data", "split", "sites", "train", "export", "report", "review"):
    run(sys.executable, f"model/{step}.py")
run(sys.executable, "-m", "unittest", "discover", "-s", "model")
run(NPM, "test", folder=ROOT / "app", WRITE_PARITY="1")
run(NPM, "run", "benchmark", folder=ROOT / "app")
