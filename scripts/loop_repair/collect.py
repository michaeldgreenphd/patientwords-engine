"""Verify and preserve one exploratory Actions run. No log or environment downloads."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import math
import re
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path

from . import BRANCH, DATA, REPO, REQUEST, ROOT, WORKFLOW, Row, encode, read


def api(resource: str) -> bytes:
    return subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{resource}"], stderr=subprocess.PIPE)


def hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def preserve(path: Path, content: bytes) -> None:
    """Write once, including after interrupted or failed measurements."""
    if path.exists():
        if path.read_bytes() != content:
            raise ValueError(f"Conflicting record for {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(content)


def verify(archive: bytes, artifact: Row, identity: Row) -> bytes:
    if (artifact["digest"] != "sha256:" + hash_bytes(archive) or artifact["size_in_bytes"] != len(archive)
            or artifact["workflow_run"]["id"] != identity["run"]
            or artifact["workflow_run"]["head_sha"] != identity["commit"]
            or artifact["name"] != f"exploratory-loop-{identity['run']}"):
        raise ValueError("Wrong run, archive size or digest")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        name = "loop-measurements.json"
        if z.namelist() != [name] or z.infolist()[0].file_size > 180_000_000:
            raise ValueError("Unexpected archive member")
        content = z.read(name)
    raw = json.loads(content)
    if any(raw[k] != v for k, v in identity.items()):
        raise ValueError("Mismatched measurement identity")
    return content


def cost(job: Row) -> Row:
    if job["status"] != "completed" or job["run_attempt"] != 1:
        raise ValueError("Unfinished or repeated job")
    seconds = 0
    if job["conclusion"] != "skipped" and job.get("started_at"):
        start, end = (datetime.fromisoformat(job[k].replace("Z", "+00:00")) for k in ("started_at", "completed_at"))
        seconds = (end - start).total_seconds()
        if seconds < 0:
            raise ValueError("Clock error")
    elif job["conclusion"] != "skipped":
        raise ValueError("Missing start")
    return dict(id=job["id"], name=job["name"], conclusion=job["conclusion"],
                start=job["started_at"], end=job["completed_at"],
                minutes=0 if job["conclusion"] == "skipped" else max(1, math.ceil(seconds / 60)))


def check_artifact(receipt: Row) -> None:
    """Parking may run the public request guard only. No client, credential or output."""
    if receipt["operation"] == "park":
        active = [j["name"] for j in receipt["jobs"] if j["conclusion"] != "skipped"]
        if active != ["check"] or receipt["artifact"] is not None:
            raise ValueError("Unexpected activity while parked")
    elif receipt["conclusion"] == "success" and not receipt["artifact"]:
        raise ValueError("Missing measurement")


def collect(run: int, archive_path: Path | None = None) -> None:
    base = f"runs/{run}"
    info = json.loads(api(base))
    sha = info["head_sha"]
    if (info["id"] != run or info["repository"]["full_name"] != REPO or info["head_branch"] != BRANCH
            or info["event"] != "push" or info["path"] != str(WORKFLOW.relative_to(ROOT))
            or info["run_attempt"] != 1 or info["status"] != "completed" or not re.fullmatch("[a-f0-9]{40}", sha)):
        raise ValueError("Not a completed first attempt on the study branch")
    joblist = json.loads(api(base + "/jobs?per_page=100"))
    jobs = joblist["jobs"]
    if (not jobs or len(jobs) != joblist["total_count"] or len({j["id"] for j in jobs}) != len(jobs)
            or any(j["run_id"] != run or j["head_sha"] != sha for j in jobs)):
        raise ValueError("Wrong or incomplete jobs")
    charges = [cost(j) for j in sorted(jobs, key=lambda j: j["id"])]
    source = subprocess.check_output(["git", "show", f"{sha}:{REQUEST.relative_to(ROOT)}"], cwd=ROOT)
    config = json.loads(source)
    identity = dict(status="exploratory", run=run, commit=sha, operation=config["operation"],
                    request_sha256=hash_bytes(source))
    receipt = dict(id=run, nonce=config["nonce"], commit=sha, operation=config["operation"],
                   conclusion=info["conclusion"], jobs=charges, minutes=sum(j["minutes"] for j in charges),
                   request_sha256=identity["request_sha256"], artifact=None)
    folder = DATA / "raw" / str(run)
    preserve(folder / "request.json", source)
    if "work.json" in config["pins"]:
        work = subprocess.check_output(["git", "show", f"{sha}:{DATA.relative_to(ROOT)}/work.json"], cwd=ROOT)
        if hash_bytes(work) != config["pins"]["work.json"]:
            raise ValueError("Mismatched work list")
        preserve(folder / "work.json", work)
    listing = json.loads(api(base + "/artifacts?per_page=100"))
    if len(listing["artifacts"]) != listing["total_count"] or listing["total_count"] > 1:
        raise ValueError("Unexpected artifact count")
    for artifact in listing["artifacts"]:
        archive = archive_path.read_bytes() if archive_path else api(f"artifacts/{artifact['id']}/zip")
        body = verify(archive, artifact, identity)
        result = json.loads(body)
        if info["conclusion"] == "success" and result["outcome"] not in ("complete", "absent"):
            raise ValueError("Incomplete run marked successful")
        receipt["artifact"] = dict(id=artifact["id"], zip_sha256=hash_bytes(archive), json_sha256=hash_bytes(body),
                                   outcome=result["outcome"])
        if config["operation"] == "probe":
            preserve(folder / "measurements.json", body)
        else:
            preserve(folder / "measurements.json.gz", gzip.compress(body, mtime=0))
    check_artifact(receipt)
    path = DATA / "runs.json"
    ledger = read(path)
    existing = [item for item in ledger["runs"] if item["id"] == run]
    if existing and existing != [receipt]:
        raise ValueError("Refuse conflicting receipt")
    if not existing:
        ledger["runs"].append(receipt)
        path.write_bytes(encode(ledger))
    print(run, receipt["conclusion"], receipt["minutes"], "minutes, total", sum(r["minutes"] for r in ledger["runs"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    collect(args.run, args.archive)
