"""Run one job on a hosted runner, record its outcome, and copy its files into the checkout.

The workflow log and the status file are public: no job prints conversation text, and a failure records only the kind
of error and the lines of code, not the error's message.
"""

from __future__ import annotations

import importlib
import json
import os
import platform
import resource
import shutil
import sys
import time
import traceback
from pathlib import Path

from . import RAW, REQUEST, SEALED, STATUS, Row, read, write

LARGEST = 25_000_000


def provenance() -> Row:
    return dict(status="exploratory", run=os.environ.get("GITHUB_RUN_ID"), commit=os.environ.get("GITHUB_SHA"), label=os.environ.get("LABEL"),
                machine=platform.machine(), python=platform.python_version(), runner_image=os.environ.get("ImageVersion"))


def main() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    job = next(i for i in read(REQUEST)["jobs"] if i["label"] == os.environ["LABEL"])
    start = time.time()
    meta = dict(**provenance(), kind=job["kind"], args=job.get("args", {}))
    try:
        module = importlib.import_module(f"scripts.barrier_next_step.{job['kind']}")
        result = module.run(dict(job.get("args", {}), output=str(root), label=job["label"], meta=meta))
    except Exception as error:  # The message can hold text of a conversation, so only the place is recorded.
        lines = [f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in traceback.extract_tb(error.__traceback__)]
        write(root / f"{job['label']}.failure.json", dict(meta, error=type(error).__name__, trace=lines))
        print("failed:", type(error).__name__, *lines, sep="\n", flush=True)
        sys.exit(1)
    write(root / f"{job['label']}.json", dict(result, meta=dict(
        meta, seconds=round(time.time() - start, 1), peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)), indent=None)


def status() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    row = dict(**provenance(), outcome=os.environ["OUTCOME"])
    write(root / f"{row['label']}.status.json", row)


def collect(source: Path, run: str) -> None:
    """Copy result files into the repository. A file that differs from a saved one gets the run number in its name."""
    for path in sorted(p for p in source.iterdir() if p.is_file()):
        if path.stat().st_size > LARGEST:
            raise ValueError(f"Too large to commit: {path.name}")
        if path.name.endswith((".status.json", ".failure.json")):
            target = STATUS / f"{run}-{path.name}"
        else:
            target = (SEALED if path.suffix == ".cms" else RAW) / path.name
            if target.exists() and target.read_bytes() != path.read_bytes():
                target = target.with_name(f"{path.name.split('.')[0]}.{run}{''.join(path.suffixes)}")
        if path.suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, target)
        print("saved", target.name)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "status":
        status()
    elif command == "collect":
        collect(Path(sys.argv[2]), os.environ["GITHUB_RUN_ID"])
    else:
        main()
