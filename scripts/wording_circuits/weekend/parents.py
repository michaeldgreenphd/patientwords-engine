"""Verify exploratory request ancestry in the full local checkout, without a network or model."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .. import REQUEST
from ..emergency import digest
from ..rules import groups
from . import PAGES, ROOT, STAGES, audit, jobs, record, windows


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def parents() -> None:
    audit.history()
    top = Path(git("rev-parse", "--show-toplevel").decode().strip())
    request = REQUEST.resolve().relative_to(top).as_posix()
    for run, block in groups(jobs(), "run").items():
        spec = record(run, "request")
        stage, commit = spec["stage"], spec["commit"]
        parent = git("rev-parse", commit + "^").decode().strip()
        prior = STAGES[:STAGES.index(stage)]
        plan = PAGES / f"plan_{stage}.md"
        files = [plan, ROOT / "window_rule.json", Path(windows.__file__)]
        if prior:
            files.append(ROOT / "window.json")
        files.extend(ROOT / f"result_{s}.json" for s in prior)
        req = json.loads(git("show", f"{commit}:{request}"))
        if (block[0]["stage"] != stage or digest(plan) != spec["plan_sha256"]
                or git("diff", "--name-only", parent, commit).decode().splitlines() != [request]
                or any(spec[k] != v for k, v in req.items())):
            raise ValueError("Request commit or plan differs")
        git("merge-base", "--is-ancestor", commit, "HEAD")
        for p in files:
            rel = p.resolve().relative_to(top).as_posix()
            if git("show", f"{parent}:{rel}") != p.read_bytes():
                raise ValueError(f"Missing or different {rel} in parent of {commit}")
        print("exploratory", stage, run, commit[:10], "plan verified in parent", parent[:10])


if __name__ == "__main__":
    parents()
