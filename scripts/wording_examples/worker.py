"""Run one measurement job on a hosted runner, record its outcome, and collect finished jobs."""

from __future__ import annotations

import importlib
import json
import os
import platform
import re
import resource
import shutil
import sys
import time
from pathlib import Path

from . import RAW, REQUEST, STATUS, Row, read, write


def item() -> Row:
    label = os.environ["LABEL"]
    return next(i for i in read(REQUEST)["jobs"] if i["label"] == label)


def tail(text: str) -> list[str]:
    """Keep the last log lines without links, credentials or terminal codes."""
    text = re.sub(r"https?://\S+|hf_[A-Za-z0-9]{10,}|(?i:bearer)\s+\S+", "[link]", text)
    text = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", text)
    return [line[:400] for line in text.splitlines()[-40:]]


def provenance() -> Row:
    return dict(status="exploratory", run=os.environ.get("GITHUB_RUN_ID"), commit=os.environ.get("GITHUB_SHA"),
                label=os.environ.get("LABEL"), machine=platform.machine(), python=platform.python_version(),
                runner_image=os.environ.get("ImageVersion"))


def main() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    job = item()
    start = time.time()
    meta = dict(**provenance(), kind=job["kind"])
    module = importlib.import_module(f"scripts.wording_examples.{job['kind']}")
    result = module.run(dict(job.get("args", {}), output=str(root), label=job["label"], meta=meta))
    if result is not None:
        write(root / f"{job['label']}.json", finished(result, dict(meta, seconds=round(time.time() - start, 1),
              peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)), indent=None)


def finished(result: Row, meta: Row) -> Row:
    """The result with the final facts about its job. Kinds that save as they go already carry a meta field, which this one replaces."""
    return dict({k: v for k, v in result.items() if k != "meta"}, meta=meta)


def status() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    log = Path(os.environ["JOB_LOG"])
    row = dict(**provenance(), outcome=os.environ["OUTCOME"])
    if row["outcome"] != "success":
        row["last_lines"] = tail(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else []
    write(root / f"{row['label']}.status.json", row)


def collect(source: Path, run: str) -> None:
    """Copy result files into the repository. A file that differs from a saved one gets the run number in its name."""
    RAW.mkdir(parents=True, exist_ok=True)
    STATUS.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*")):
        if path.is_dir():
            continue
        if path.stat().st_size > 20_000_000:
            raise ValueError(f"Too large to commit: {path.name}")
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
        collect(Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else os.environ["GITHUB_RUN_ID"])
    else:
        main()
