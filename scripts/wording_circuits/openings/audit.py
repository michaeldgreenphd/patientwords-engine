"""Rebuild the exploratory job ledger and match each raw row to its own worker archive."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path

from .. import Row
from ..followups.audit import read_archive
from ..lessons.audit import compare
from ..lessons.runtime import elapsed
from ..rules import groups
from . import ROOT, TIMING, WORKERS, design, jobs, observations, record, rescore, validate


@dataclass
class History:
    used: int = 0
    failures: int = 0
    accepted: dict[str, str] = field(default_factory=dict)
    receipts: list[Row] = field(default_factory=list)
    study: Row | None = None
    stopped: bool = False

    def next_request(self) -> Row:
        if self.stopped or self.failures >= 2:
            raise ValueError("A check failed or two workers failed")
        first = record(self.accepted[TIMING], TIMING) if TIMING in self.accepted else None
        return design.config(self.used, first, self.study, list(self.accepted))

    def accept(self, label: str, worker: Row) -> None:
        if label in self.accepted:
            raise ValueError("Cannot overwrite a completed worker")
        for other, run in self.accepted.items():
            design.agreement(design.vector(record(run, other)), design.vector(worker))
        self.accepted[label] = worker["run"]


def verify(path: Path, run: str, label: str, digest: str) -> int:
    if label not in (TIMING, *WORKERS) or not run.isdigit():
        raise ValueError("Unknown worker")
    worker, raw = read_archive(path, digest, label.removeprefix("cs-"))
    req = record(run, "request")
    if (worker != record(run, label) or worker["run"] != run or req["run"] != run
            or worker["commit"] != req["commit"] or worker["stage"] != req["stage"]
            or worker["item"] != design.items(req)[req["workers"].index(label)]
            or len(raw) != req["counts"][label]
            or any(r["run"] != run or r["commit"] != worker["commit"] or r["worker"] != label for r in raw)):
        raise ValueError("Unexpected archive, status or request")
    compare(observations(run, label), raw)
    return len(raw)


def charges(block: list[Row], spec: Row, seen: set[str]) -> int:
    """Reconstruct all reservations before charging elapsed time rounded up per job."""
    workers = spec["workers"]
    limits = {"plan": 5, **dict.fromkeys(workers, spec["timeout"]), "collect": 15}
    if spec["minutes_before"] + sum(limits.values()) > design.BUDGET:
        raise ValueError("Request exceeds available runner minutes")
    if block[0]["outcome"] == "failure":
        # A checkout failure precedes even the expansion of the matrix. GitHub lists
        # one skipped measure step and a skipped collector. Neither reserves a new run.
        if [j["outcome"] for j in block] != ["failure", "skipped", "skipped"]:
            raise ValueError("Unexpected jobs after a failed plan")
        limits = {"plan": 5, "measure": len(workers) * spec["timeout"], "collect": 15}
    if [j["label"] for j in block] != list(limits):
        raise ValueError("Missing, duplicated or unexpected job")
    total = 0
    for job in block:
        label = job["label"]
        role = "worker" if label in workers else label
        cost = 0 if job["outcome"] == "skipped" else elapsed(job["started"], job["finished"])
        if (job["role"] != role or job["status"] != "exploratory" or job["stage"] != spec["stage"]
                or job["job"] in seen or not job["job"].isdigit() or job["run"] != block[0]["run"]
                or int(job["requested"]) != limits[label] or int(job["used"]) != cost or cost < 0
                or (block[0]["outcome"] == "success" and role != "worker" and job["outcome"] != "success")
                or (role == "worker" and spec["estimate_minutes"] is not None
                    and int(job["estimate"]) != spec["estimate_minutes"])):
            raise ValueError("Invalid job, estimate or elapsed minutes")
        total += cost
        seen.add(job["job"])
    return total


def inspect_worker(history: History, req: Row, job: Row, expected: set[str]) -> None:
    run, label = job["run"], job["label"]
    if label in req["missing"]:
        if req["counts"][label] or job["outcome"] == "success":
            raise ValueError("Cannot treat a completed worker as missing")
        history.failures += 1
        return
    worker = record(run, label)
    receipt = record(run, label + "-archive")
    rows = observations(run, label)
    expected.update([f"{run}-{label}.json", f"{run}-{label}-archive.json"])
    if rows:
        expected.add(f"{run}-{label}.csv")
    if (any(r["status"] != "exploratory" or r["run"] != run or r["stage"] != req["stage"]
            for r in (worker, receipt))
            or receipt["label"] != label or receipt["rows"] != len(rows) or req["counts"][label] != len(rows)
            or not re.fullmatch("sha256:[0-9a-f]{64}", receipt["digest"])
            or type(receipt["artifact"]) is not int or receipt["artifact"] <= 0
            or worker["outcome"] != job["outcome"] or worker["commit"] != req["commit"]
            or worker["item"] != design.items(req)[req["workers"].index(label)]
            or any(r["worker"] != label or r["commit"] != req["commit"] or r["run"] != run for r in rows)):
        raise ValueError("Worker, job, raw data or archive mismatch")
    history.receipts.append(receipt)
    failed = worker["outcome"] != "success" or bool(worker.get("stopped_for_upload"))
    if failed != (label in req["failed"]):
        raise ValueError("Failure not reflected in request")
    if worker.get("invalid_check") or worker.get("method_passed") is False:
        history.stopped = True
    elif failed:
        history.failures += 1
    elif worker.get("method_passed") is not True:
        raise ValueError("Missing method check")
    else:
        validate.check(req, worker, rows)
        history.accept(label, worker)


def check_index() -> History:
    """The local checks do not require network access. Verify downloaded bytes separately."""
    rescore.render(check=True)
    history = History()
    seen: set[str] = set()
    expected = set()
    for run, block in groups(jobs(), "run").items():
        if not run.isdigit():
            raise ValueError("Invalid run")
        spec = history.next_request()
        req = record(run, "request")
        expected.add(f"{run}-request.json")
        if (any(req[k] != v for k, v in spec.items()) or req["run"] != run
                or not re.fullmatch("[0-9a-f]{40}", req["commit"])
                or req["partial"] != bool(req["failed"] or req["missing"] or req.get("setup_failed"))
                or not set(req["failed"] + req["missing"]) <= set(req["workers"])
                or set(req["failed"]) & set(req["missing"])
                or set(req["counts"]) != set(req["workers"]) or req["rows"] != sum(req["counts"].values())):
            raise ValueError("Unexpected request, order, coverage or reservation")
        history.used += charges(block, spec, seen)
        if block[0]["outcome"] != "success":
            if (not req.get("setup_failed") or req["rows"] or req["missing"] or req["failed"]
                    or any(j["outcome"] != "skipped" for j in block[1:])):
                raise ValueError("Expected only a failed setup and the skipped dependent jobs")
            continue
        if req.get("setup_failed"):
            raise ValueError("Cannot exclude a run that started")
        if spec["stage"] == "replies":
            history.study = spec
        for job in block[1:-1]:
            inspect_worker(history, req, job, expected)
    paths = {p.name for p in (ROOT / "status").glob("*")}
    if (history.used > design.BUDGET or paths != expected
            or len({r["artifact"] for r in history.receipts}) != len(history.receipts)):
        raise ValueError("Unaccounted measurements, archives or charges")
    return history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--run")
    parser.add_argument("--label")
    parser.add_argument("--digest")
    args = parser.parse_args()
    single = args.zip, args.run, args.label, args.digest
    if any(single):
        if not all(single) or args.archives:
            parser.error("Supply zip, run, label and digest together")
        print(f"exploratory {args.label} · {verify(*single)} rows matched")
        return
    history = check_index()
    print("exploratory ·", history.used, "minutes ·", len(history.receipts), "archives")
    if args.archives:
        for receipt in history.receipts:
            path = args.archives / f"cs221m-{receipt['artifact']}.zip"
            n = verify(path, receipt["run"], receipt["label"], receipt["digest"])
            print(receipt["run"], receipt["label"], "· SHA-256, status and", n, "rows matched")


if __name__ == "__main__":
    main()
