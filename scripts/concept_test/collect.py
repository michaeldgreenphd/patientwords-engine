"""Verify first-attempt CI archives and record every job's minutes, including failures.

    python -m scripts.concept_test.collect RUN_ID ...

Read metadata with the GitHub CLI. Supply --archives DIR for pre-downloaded ZIPs
under DIR/RUN_ID/ARTIFACT_ID.zip if the local network blocks artifact redirects. Originals
are saved byte for byte, with a separate digest receipt. Never extract a path
supplied by an archive or mix a second attempt into an earlier record.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import zipfile
from pathlib import Path

from scripts.wording_examples.minutes import load, merge, rows_of, save

from . import BRANCH, DATA, LEDGER, REPO, REQUEST, ROOT, Row, digest, read, write

WORKFLOW = ".github/workflows/concept_test.yml"
PREFIX = "exploratory-concept-"


def api(path: str) -> bytes:
    return subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{path}"], stderr=subprocess.PIPE)


def hashed(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_zip(archive: bytes, entry: Row, label: str) -> bytes:
    if entry["digest"] != "sha256:" + hashed(archive) or entry["size_in_bytes"] != len(archive):
        raise ValueError("GitHub archive digest or size mismatch")
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        if source.namelist() != [label + ".json"] or source.infolist()[0].file_size > 50_000_000:
            raise ValueError("Unexpected archive member")
        return source.read(label + ".json")


def store(path: Path, content: bytes) -> None:
    if path.exists():
        if path.read_bytes() != content:
            raise ValueError(f"Refusing to change {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(content)


def collect(run: str, archives: Path | None = None) -> None:
    if not run.isdecimal():
        raise ValueError("Expected a run number")
    endpoint = f"runs/{run}"
    info = json.loads(api(endpoint))
    if (info["head_branch"] != BRANCH or info["path"] != WORKFLOW or info["event"] != "push"
            or info["run_attempt"] != 1 or info["status"] != "completed" or str(info["id"]) != run):
        raise ValueError("Expected a completed first attempt on this branch")
    jobs = json.loads(api(f"{endpoint}/jobs?per_page=100"))
    if len(jobs["jobs"]) != jobs["total_count"]:
        raise ValueError("Incomplete job listing")
    rows = rows_of(run, jobs["jobs"])
    total = save(merge(load(LEDGER), rows), LEDGER)
    print("Used", sum(r["minutes"] for r in rows), "minutes in", run, "total", total)
    commit = info["head_sha"]
    raw = subprocess.check_output(["git", "show", f"{commit}:{REQUEST.relative_to(ROOT)}"], cwd=ROOT)
    config = json.loads(raw)
    expected = {PREFIX + j["label"]: j for j in config["jobs"]}
    folder = DATA / "raw" / run
    store(folder / "request.json", raw)
    listing = json.loads(api(f"{endpoint}/artifacts?per_page=100"))
    if listing["total_count"] != len(listing["artifacts"]):
        raise ValueError("Incomplete artifact list")
    receipts = []
    for entry in sorted(listing["artifacts"], key=lambda a: a["name"]):
        job = expected.pop(entry["name"])
        label = job["label"]
        path = folder / (label + ".json")
        source = (api(f"artifacts/{entry['id']}/zip") if archives is None else
                  (archives / run / f"{entry['id']}.zip").read_bytes())
        body = verify_zip(source, entry, label)
        data = json.loads(body)
        meta = data["meta"]
        if (meta["run"] != run or meta["commit"] != commit or meta["label"] != label or meta["status"] != "exploratory"
                or data["job"] != job or data["request_sha256"] != hashed(raw)
                or data["pins_sha256"] != digest(DATA / "pins.json")):
            raise ValueError("Job metadata or request mismatch")
        if info["conclusion"] == "success" and not data["complete"]:
            raise ValueError(f"Incomplete job reported success: {label}")
        store(path, body)
        receipts.append(dict(label=label, artifact=entry["id"], zip_sha256=entry["digest"].split(":")[1],
                             sha256=digest(path), complete=data["complete"], rows=len(data["rows"])))
        print(label, data["complete"], len(data["rows"]), "rows")
    if expected and info["conclusion"] == "success":
        raise ValueError("Missing artifacts in successful run")
    receipt = dict(status="exploratory", run=run, commit=commit, conclusion=info["conclusion"],
                   request_sha256=hashed(raw), artifacts=receipts, missing=sorted(expected))
    path = folder / "receipt.json"
    if path.exists() and read(path) != receipt:
        raise ValueError("Receipt changed")
    if not path.exists():
        write(path, receipt, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+")
    parser.add_argument("--archives", type=Path)
    args = parser.parse_args()
    for run in args.runs:
        collect(run, args.archives)
