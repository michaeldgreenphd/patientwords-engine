"""Run one job with the code of a pinned commit, checked out beside this branch.

    python -m scripts.version_check.worker CHECKOUT

The pinned commit's own worker measures and writes. This file hands it the job, and records the
installed packages and the processor, because both can move a number. One file of the checkout is
replaced, where the newest transformers would otherwise refuse the load: this branch's model loader, which can still confirm the
pinned commit under transformers 5.27.1. The loader is otherwise identical.
"""

from __future__ import annotations

import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import REQUEST

LOADER = "scripts/logits_eval.py"
CONCEPT_DRIVER = """
import os, sys, time
from pathlib import Path
import torch
from scripts.concept_test import worker
from scripts.wording_examples import read, write
job = read(Path(sys.argv[1]))
target = Path(os.environ["OUTPUT_DIR"]) / (job["label"] + ".json")
record = dict(meta=worker.provenance(), job=job, complete=False, rows=[])
start = time.monotonic()
with torch.inference_mode():
    for row in worker.measure(job, record):
        record["rows"].append(row)
        record["meta"]["seconds"] = round(time.monotonic() - start, 1)
        write(target, record, indent=None)
if not record["rows"]:
    raise ValueError("Empty measurement")
record["complete"] = True
write(target, record, indent=None)
print(job["label"], len(record["rows"]), "rows")
"""


def processor() -> str:
    for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return platform.processor()


def main() -> None:
    env, label = os.environ["ENVIRONMENT"], os.environ["LABEL"]
    checkout, out = Path(sys.argv[1]).resolve(), Path(os.environ["OUTPUT_DIR"])
    out.mkdir(parents=True, exist_ok=True)
    job = next(j for j in json.loads(REQUEST.read_text(encoding="utf-8"))["jobs"] if (j["env"], j["label"]) == (env, label))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=checkout, check=True, capture_output=True, text=True).stdout.strip()
    packages = {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()}
    start = time.time()
    environ = dict(os.environ, PYTHONPATH=str(checkout))
    replaced = LOADER if env == "new" or (env, job["suite"]) == ("graphs-new", "patch") else None
    if replaced:  # transformers 5.27.1 records no commit on a loaded model, and the paper's loader then refuses it
        shutil.copyfile(Path(__file__).resolve().parents[2] / replaced, checkout / replaced)
    if job["suite"] == "paper":
        request = checkout / "data/exploratory/wording_examples/run_request.json"
        request.write_text(json.dumps(dict(status="exploratory", jobs=[{k: job[k] for k in ("label", "kind", "minutes", "args")}])), encoding="utf-8")
        command = [sys.executable, "-u", "-m", "scripts.wording_examples.worker"]
    elif job["suite"] == "concept":
        plan = out.parent / "job.json"
        plan.write_text(json.dumps(dict(job["args"], label=label, kind=job["kind"], minutes=job["minutes"])), encoding="utf-8")
        command = [sys.executable, "-u", "-c", CONCEPT_DRIVER, str(plan)]
    else:
        command = [sys.executable, "-u", "scripts/activation_patch.py", *job["args"]["flags"], "--out", str(out)]
    code = subprocess.run(command, cwd=checkout, env=environ, check=False).returncode
    (out / f"environment-{label}.json").write_text(json.dumps(dict(
        job=job, code_commit=head, replaced_file=replaced, exit_code=code, seconds=round(time.time() - start), python=platform.python_version(),
        processor=processor(), packages=dict(sorted(packages.items()))), indent=1), encoding="utf-8")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
