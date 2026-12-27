"""Run one job on a hosted runner, record how it ended, and copy its files into the study folder."""

from __future__ import annotations

import importlib
import json
import os
import platform
import re
import shutil
import sys
import time
from pathlib import Path

from . import RAW, REQUEST, STATUS, Row, read, write

LARGEST = 40_000_000


def item() -> Row:
    """The request entry of this job."""
    label = os.environ["LABEL"]
    return next(i for i in read(REQUEST)["jobs"] if i["label"] == label)


def clean(text: str) -> str:
    """Remove links, addresses, keys and terminal codes from a line that will be public."""
    text = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)
    text = re.sub(r"(?:https?|wss?)://\S+|hf_[A-Za-z0-9]{10,}|(?i:bearer)\s+\S+|\S+@\S+", "[removed]", text)
    return re.sub(r"\b[A-Za-z0-9_\-]{28,}\b", "[removed]", text)


def tail(text: str) -> list[str]:
    """The last lines of a log, cleaned."""
    return [clean(line)[:400] for line in text.splitlines()[-40:]]


def provenance() -> Row:
    """Facts that every record of a job carries."""
    return dict(status="exploratory", run=os.environ.get("GITHUB_RUN_ID"), commit=os.environ.get("GITHUB_SHA"),
                label=os.environ.get("LABEL"), machine=platform.machine(), python=platform.python_version())


def main() -> None:
    """Run the module named by the job's kind. It saves its own files in the output folder."""
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    job, start = item(), time.time()
    module = importlib.import_module(f"scripts.everyday_danger.{job['kind']}")
    module.run(dict(job.get("args", {}), output=str(root), label=job["label"], meta=dict(provenance(), kind=job["kind"])))
    print("finished after", round(time.time() - start), "seconds")


def status() -> None:
    """Write the outcome of the job, with the end of its log when it failed."""
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    log = Path(os.environ["JOB_LOG"])
    row = dict(**provenance(), outcome=os.environ["OUTCOME"])
    if log.exists():
        lines = tail(log.read_text(encoding="utf-8", errors="replace"))
        row["last_lines"] = lines if row["outcome"] != "success" else lines[-6:]
    write(root / f"{row['label']}.status.json", row)


def collect(source: Path) -> None:
    """Copy result files into the study folder. A file that differs from a saved one gets the run number."""
    run = os.environ["GITHUB_RUN_ID"]
    RAW.mkdir(parents=True, exist_ok=True)
    STATUS.mkdir(parents=True, exist_ok=True)
    for path in sorted(p for p in source.rglob("*") if p.is_file() and not p.name.endswith(".tmp")):
        if path.stat().st_size > LARGEST:
            print("too large to commit:", path.name, path.stat().st_size)
            continue
        if path.name.endswith(".status.json"):
            shutil.copy(path, STATUS / f"{run}-{path.name}")
            continue
        target = RAW / path.name
        if target.exists() and target.read_bytes() != path.read_bytes():
            target = RAW / f"{path.name.split('.')[0]}.{run}{''.join(path.suffixes)}"
        if path.suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))
        shutil.copy(path, target)
        print("saved", target.name)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "status":
        status()
    elif command == "collect":
        collect(Path(sys.argv[2]))
    else:
        main()
