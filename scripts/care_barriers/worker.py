"""Run one job on a hosted runner and hand over its files in the draft release.

The workflow log is public: no job prints a person's text, and a failure prints only the kind of error and the lines of
code, not the error's message.
"""

from __future__ import annotations

import importlib
import json
import os
import resource
import sys
import time
import traceback
import urllib.request
from pathlib import Path

from . import REQUEST, Row, read, write
from .seal import seal

PER_FILE = 20000  # Candidates in one encrypted file.


def upload(path: Path) -> None:
    """Add one file to the draft release. A draft is visible only to people who can write to the repository."""
    url = f"https://uploads.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/releases/{os.environ['RELEASE_ID']}/assets?name={path.name}"
    head = {"Authorization": f"Bearer {os.environ['TOKEN']}", "Content-Type": "application/octet-stream"}
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=path.read_bytes(), headers=head, method="POST"), timeout=300) as answer:
                print("uploaded", path.name, path.stat().st_size, answer.status, flush=True)
                return
        except Exception as error:
            print("upload failed:", type(error).__name__, getattr(error, "code", ""), flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError("upload")


def main() -> None:
    root = Path(os.environ["OUTPUT_DIR"])
    root.mkdir(parents=True, exist_ok=True)
    label = os.environ["LABEL"]
    job = next(i for i in read(REQUEST)["jobs"] if i["label"] == label)
    start = time.time()
    meta: Row = dict(status="exploratory", run=os.environ.get("GITHUB_RUN_ID"), commit=os.environ.get("GITHUB_SHA"), label=label, kind=job["kind"], args=job.get("args", {}))
    code = 0
    try:
        module = importlib.import_module(f"scripts.care_barriers.{job['kind']}")
        result, rows = module.run(dict(job.get("args", {}), label=label, output=root))
    except Exception as error:  # The message can hold a person's text, so only the place is recorded.
        lines = [f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in traceback.extract_tb(error.__traceback__)]
        result, rows, code = dict(error=type(error).__name__, code=str(getattr(error, "code", "")), trace=lines), [], 1
        print("failed:", type(error).__name__, *lines, sep="\n", flush=True)
    meta |= dict(seconds=round(time.time() - start), peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    for i in range(0, len(rows), PER_FILE):
        path = root / f"{meta['run']}-{label}-{i // PER_FILE}.cms"
        seal(rows[i : i + PER_FILE], path)
        upload(path)
    path = root / f"{meta['run']}-{label}.json"
    write(path, dict(result, meta=meta))
    upload(path)
    print(json.dumps(dict(label=label, seconds=meta["seconds"], kept=len(rows))), flush=True)
    sys.exit(code)


if __name__ == "__main__":
    main()
