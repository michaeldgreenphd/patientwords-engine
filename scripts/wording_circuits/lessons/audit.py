"""Verify exploratory provenance and compare every CSV field with the original Actions zip."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

from .. import Row
from ..rules import groups
from . import ROOT, load, runtime


def compare(rows: list[Row], source: list[Row]) -> None:
    """Do not coerce numeric strings, reround, reorder records or accept extra fields."""
    if len(rows) != len(source):
        raise ValueError("Different number of recorded rows")
    for i, (saved, raw) in enumerate(zip(rows, source, strict=True), 1):
        expected = {k: "" if v is None else str(v) for k, v in raw.items()}
        if saved != expected:
            raise ValueError(f"Archive and CSV differ at row {i}")


def verify(path: Path, run: str, digest: str, stage: str) -> int:
    """Check the supplied GitHub digest before opening the archive. Never extract it."""
    if "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Archive hash mismatch")
    if not run.isdigit() or stage not in runtime.STAGES:
        raise ValueError("Unknown worker")
    label = f"cs-{stage}"
    file = f"{label}.json"
    data = f"{label}.jsonl"
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) - {file, data}:
            raise ValueError("Unexpected artifact contents")
        status = json.loads(archive.read(file))
        source = [json.loads(line) for line in archive.read(data).splitlines()] if data in names else []
    if (status["run"] != run or status["stage"] != stage
            or status != json.loads((ROOT / f"status/{run}-{file}").read_bytes())):
        raise ValueError("Wrong worker status")
    request = json.loads((ROOT / f"status/{run}-request.json").read_bytes())
    if (request["rows"] != len(source) or request["stage"] != stage or request["commit"] != status["commit"]
            or any(r["run"] != run or r["commit"] != request["commit"] for r in source)):
        raise ValueError("Artifact provenance does not match the request")
    compare([r for r in runtime.existing(stage) if r["run"] == run], source)
    return len(source)


def reservations(jobs: list[Row]) -> dict[str, int]:
    """Reconstruct the budget before each request, using full limits for admission only."""
    result = {}
    charged = 0
    for run, history in groups(jobs, "run").items():
        stages = {j["stage"] for j in history}
        roles = {j["role"]: j for j in history}
        if (len(stages) != 1 or not stages <= runtime.STAGES.keys() or len(roles) != len(history)
                or "plan" not in roles or roles.keys() - {"plan", "collect", "worker"}):
            raise ValueError("Ambiguous setup, worker or collector")
        limit = sum(int(j["requested"]) for j in history)
        if charged + limit > runtime.BUDGET:
            raise ValueError("Request exceeded available runner minutes")
        result[run] = charged
        charged += sum(int(j["used"]) for j in history)
    return result


def job_table() -> str:
    """Print the handoff table from the same jobs used to authorize work."""
    jobs = load("jobs")
    reservations(jobs)
    lines = [
        "| Stage | Run | Job | Role | Estimate | Limit | Used | Total | Result |",
        "|---|---|---|---|---:|---:|---:|---:|---|",
    ]
    total = 0
    for j in jobs:
        total += int(j["used"])
        url = "https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/" + j["run"]
        lines.append(f"| `{j['stage']}` | [{j['run']}]({url}) | [{j['job']}]({url}/job/{j['job']}) | "
                     f"{j['role']} | {j['estimate']} | {j['requested']} | {j['used']} | {total} | "
                     f"{j['outcome']}, {j['data']} |")
    return "\n".join(lines)


def check_index() -> None:
    """Offline checks cover the ledger and collection. The zip comparison is separate."""
    if runtime.spent() > runtime.BUDGET:
        raise ValueError("Runner budget exceeded")
    jobs = load("jobs")
    before = reservations(jobs)
    workers = {j["run"]: j for j in jobs if j["role"] == "worker"}
    status = ROOT / "status"
    for path in status.glob("*-request.json"):
        record = json.loads(path.read_bytes())
        run = record["run"]
        if (record["minutes_before"] != before[run] or record["stage"] != workers[run]["stage"]
                or record["timeout"] != int(workers[run]["requested"])):
            raise ValueError("Job and budget history differs from request")
    for stage in runtime.STAGES:
        rows = runtime.existing(stage)
        if not rows:
            continue
        runtime.validate(stage, rows)
        runtime.prerequisite(stage)
        for run in {r["run"] for r in rows}:
            index = json.loads((ROOT / f"status/{run}-archive.json").read_bytes())
            if (workers[run]["stage"] != stage or index["status"] != "exploratory" or index["stage"] != stage
                    or index["run"] != run or not re.fullmatch("sha256:[0-9a-f]{64}", index["digest"])
                    or index["rows"] != sum(r["run"] == run for r in rows)):
                raise ValueError("Unmatched row, worker or artifact")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", action="store_true")
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--run")
    parser.add_argument("--stage", choices=runtime.STAGES)
    parser.add_argument("--digest")
    args = parser.parse_args()
    archive = (args.zip, args.run, args.digest, args.stage)
    if args.jobs and not any(archive):
        check_index()
        print(job_table())
    elif any(archive):
        if not all(archive) or args.jobs:
            parser.error("Provide --zip, --run, --stage and --digest together")
        n = verify(args.zip, args.run, args.digest, args.stage)
        print(f"exploratory {args.run} · sha256, worker status and {n} rows matched")
    else:
        check_index()
        print("exploratory ledger, method checks and measurement provenance verified offline")


if __name__ == "__main__":
    main()
