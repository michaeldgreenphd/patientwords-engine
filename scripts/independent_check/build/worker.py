"""Run one job on a hosted runner, record its outcome, and collect finished jobs."""

from __future__ import annotations

import hashlib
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


def processor() -> str | None:
    """The runners differ in speed, so the processor is kept with the times."""
    path = Path("/proc/cpuinfo")
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    return next((line.split(":", 1)[1].strip() for line in lines if line.startswith("model name")), None)


def provenance() -> Row:
    return dict(status="exploratory", processor=processor(), run=os.environ.get("GITHUB_RUN_ID"), commit=os.environ.get("GITHUB_SHA"),
                label=os.environ.get("LABEL"), machine=platform.machine(), python=platform.python_version(),
                runner_image=os.environ.get("ImageVersion"))


def main() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    job = item()
    start = time.time()
    meta = dict(**provenance(), kind=job["kind"])
    module = importlib.import_module(f"scripts.independent_check.build.{job['kind']}")
    result = module.run(dict(job.get("args", {}), output=str(root), label=job["label"], meta=meta))
    last = dict(meta, seconds=round(time.time() - start, 1), peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                states={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob("*.npz"))})
    write(root / f"{job['label']}.json", dict({k: v for k, v in result.items() if k != "meta"}, meta=last), indent=None)


def status() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    log = Path(os.environ["JOB_LOG"])
    row = dict(**provenance(), outcome=os.environ["OUTCOME"])
    if row["outcome"] != "success":
        row["last_lines"] = tail(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else []
    write(root / f"{row['label']}.status.json", row)


def collect(source: Path, run: str) -> None:
    """Copy the JSON results into the repository, and the small files of the directions. States stay in the artifact; their hashes are in the JSON."""
    RAW.mkdir(parents=True, exist_ok=True)
    STATUS.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*.json")):
        if path.stat().st_size > 20_000_000:
            raise ValueError(f"Too large to commit: {path.name}")
        if path.name.endswith(".status.json"):
            shutil.copy(path, STATUS / f"{run}-{path.name}")
            continue
        json.loads(path.read_text(encoding="utf-8"))
        target = RAW / f"{path.stem}.{run}.json"
        shutil.copy(path, target)
        print("saved", target.name)
    for path in sorted([*source.rglob("*-coords.npz"), *source.rglob("*-vectors.npz")]):
        if path.stat().st_size > 12_000_000:
            raise ValueError(f"Too large to commit: {path.name}")
        shutil.copy(path, RAW / f"{path.stem}.{run}.npz")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "status":
        status()
    elif command == "collect":
        collect(Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else os.environ["GITHUB_RUN_ID"])
    else:
        main()
