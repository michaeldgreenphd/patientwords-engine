"""Run one job on a hosted runner, record its outcome, and collect the finished files.

The steps are those of ``scripts/wording_examples/worker.py``, pointed at this study's own folders.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from scripts.wording_examples import worker as shared

from . import RAW, REQUEST, STATUS, read, write
from .request import KINDS


def main() -> None:
    label = os.environ["LABEL"]
    job = next(i for i in read(REQUEST)["jobs"] if i["label"] == label)
    if job["kind"] not in KINDS:
        raise ValueError("Unknown kind")
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    meta = dict(shared.provenance(), kind=job["kind"])
    module = importlib.import_module(f"{__package__}.{job['kind']}")
    result = module.run(dict(job["args"], output=str(root), label=label, meta=meta))
    write(root / f"{label}.json", result, indent=None)


def collect(source: Path) -> None:
    shared.RAW, shared.STATUS = RAW, STATUS
    shared.collect(source, os.environ["GITHUB_RUN_ID"])


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "run"
    if command == "status":
        shared.status()
    elif command == "collect":
        collect(Path(sys.argv[2]))
    else:
        main()
