"""Reconstruct exploratory reservations and measured rows. Only complete, checked workers can count."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .. import Row
from ..followups.audit import read_archive
from ..lessons.audit import compare
from ..lessons.runtime import elapsed
from ..openings import design as earlier
from ..request import OVERHEAD
from ..rules import groups
from . import BUDGET, STAGES, STATUS, design, jobs, raw, record, validate


def verify(path: Path, run: str, label: str, digest: str) -> int:
    """Check the bytes against GitHub, then compare both files without extracting the archive."""
    if not run.isdigit() or not re.fullmatch(r"cs-replies-[a-e][0-9]+", label):
        raise ValueError("Unknown worker or run")
    worker, rows = read_archive(path, digest, label.removeprefix("cs-"))
    req = record(run, "request")
    if (worker != record(run, label) or worker["item"] != design.items(req)[req["workers"].index(label)]
            or any(worker[k] != req[k] for k in ("stage", "commit", "run")) or req["run"] != run
            or len(rows) != req["counts"][label] or any(
                r["run"] != run or r["commit"] != req["commit"] or r["worker"] != label for r in rows)):
        raise ValueError("Worker status or source differs")
    compare(raw(run, label), rows)
    return len(rows)


@dataclass
class History:
    used: int = 0
    accepted: dict[str, str] = field(default_factory=dict)
    failures: dict[str, int] = field(default_factory=dict)
    stopped: set[str] = field(default_factory=set)
    receipts: list[Row] = field(default_factory=list)
    reference: Row | None = None

    def workers(self, stage: str) -> set[str]:
        return {name for name in self.accepted if name.startswith("cs-replies-" + stage)}

    def request(self, stage: str) -> Row:
        if stage not in design.PLANS or stage in self.stopped or self.failures.get(stage, 0) >= 2:
            raise ValueError("No plan, failed check or two infrastructure failures")
        return design.configuration(stage, self.used, self.workers(stage), self.reference)

    def fail(self, stage: str) -> None:
        self.failures[stage] = self.failures.get(stage, 0) + 1

    def rows(self, stage: str) -> list[Row]:
        labels = design.manifest(stage)
        if (self.workers(stage) != labels.keys() or stage in self.stopped or self.failures.get(stage, 0) >= 2):
            raise ValueError("No decisions from a partial or failed stage")
        return [r for label in labels for r in raw(self.accepted[label], label) if r["variant"] != "check"]


def charge(block: list[Row], spec: Row, seen: set[str]) -> int:
    workers = spec["workers"]
    if spec["minutes_before"] + OVERHEAD + spec["timeout"] * len(workers) > BUDGET:
        raise ValueError("Insufficient minutes")
    limits = {"plan": 5, **dict.fromkeys(workers, spec["timeout"]), "collect": 15}
    if block[0]["outcome"] == "failure":
        if [r["outcome"] for r in block] != ["failure", "skipped", "skipped"]:
            raise ValueError("Unexpected activity after failed planning")
        limits = {"plan": 5, "measure": len(workers) * spec["timeout"], "collect": 15}
    if [j["label"] for j in block] != list(limits):
        raise ValueError("Unaccounted or repeated job")
    used = 0
    for j in block:
        label = j["label"]
        role = "worker" if label in workers else label
        amount = 0 if j["outcome"] == "skipped" else elapsed(j["started"], j["finished"])
        if (j["role"] != role or j["status"] != "exploratory" or j["stage"] != spec["stage"]
                or j["job"] in seen or not j["job"].isdigit() or j["run"] != block[0]["run"]
                or int(j["requested"]) != limits[label] or int(j["used"]) != amount or amount < 0
                or (role == "worker" and int(j["estimate"]) != spec["estimates"][label])):
            raise ValueError("Wrong job identity, estimate or charge")
        seen.add(j["job"])
        used += amount
    return used


def inspect(h: History, req: Row, job: Row, paths: set[str]) -> None:
    run, label, stage = job["run"], job["label"], req["stage"]
    if label in req["missing"]:
        if req["counts"][label]:
            raise ValueError("Missing archive has measurements")
        h.fail(stage)
        return
    w = record(run, label)
    a = record(run, label + "-archive")
    data = raw(run, label)
    paths.update([f"{run}-{label}.json", f"{run}-{label}-archive.json"])
    if data:
        paths.add(f"{run}-{label}.csv")
    if (any(v["run"] != run or v["stage"] != stage or v["status"] != "exploratory" for v in (w, a))
            or a["label"] != label or a["rows"] != len(data) or len(data) != req["counts"][label]
            or type(a["artifact"]) is not int or a["artifact"] < 1
            or not re.fullmatch("sha256:[a-f0-9]{64}", a["digest"])
            or w["outcome"] != job["outcome"] or w["commit"] != req["commit"]
            or w["item"] != design.items(req)[req["workers"].index(label)]
            or any(r["run"] != run or r["commit"] != w["commit"] or r["worker"] != label for r in data)):
        raise ValueError("Different worker, rows or archive receipt")
    h.receipts.append(a)
    invalid = w.get("invalid_check") or w.get("method_passed") is False
    failed = bool(invalid or w["outcome"] != "success" or w.get("stopped_for_upload"))
    if failed != (label in req["failed"]):
        raise ValueError("Wrong worker outcome")
    if invalid:
        if w.get("method_passed") is False and w["outcome"] == "success" and not w.get("invalid_check"):
            validate.term_rows(req, w, data)
        h.stopped.add(stage)
    elif failed:
        h.fail(stage)
    else:
        validate.check(req, w, data)
        if label in h.accepted:
            raise ValueError("Repeated completed worker")
        if stage != "e":
            if not h.reference:
                h.reference = dict(run=run, label=label)
            prior = record(h.reference["run"], h.reference["label"])
            earlier.agreement(earlier.vector(prior), earlier.vector(w))
        h.accepted[label] = run


def history(*, strict: bool = True) -> History:
    """Allow a collector to test older finished reports before its own new receipts arrive."""
    h = History()
    seen: set[str] = set()
    paths = set()
    last = 0
    for run, block in groups(jobs(), "run").items():
        stage = block[0]["stage"]
        if not run.isdigit() or STAGES.index(stage) < last:
            raise ValueError("Unknown run or stage order")
        last = STAGES.index(stage)
        spec = h.request(stage)
        req = record(run, "request")
        paths.add(f"{run}-request.json")
        if (any(req[k] != v for k, v in spec.items()) or req["run"] != run
                or not re.fullmatch("[0-9a-f]{40}", req["commit"])
                or not set(req["failed"] + req["missing"]) <= set(req["workers"])
                or set(req["failed"]) & set(req["missing"]) or set(req["counts"]) != set(req["workers"])
                or req["rows"] != sum(req["counts"].values())
                or req["partial"] != bool(req.get("setup_failed") or req["missing"] or req["failed"])):
            raise ValueError("Wrong stage, budget or request")
        h.used += charge(block, spec, seen)
        if req.get("setup_failed"):
            if req["rows"] or block[0]["outcome"] != "failure":
                raise ValueError("Failed setup cannot produce rows")
            h.fail(stage)
            continue
        if block[0]["outcome"] != "success":
            raise ValueError("Missing failed setup record")
        for job in block[1:-1]:
            inspect(h, req, job, paths)
    if (h.used > BUDGET or len({r["artifact"] for r in h.receipts}) != len(h.receipts)
            or (strict and {p.name for p in STATUS.glob("*")} != paths)):
        raise ValueError("Unaccounted job, archive or status")
    return h


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path)
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--run")
    parser.add_argument("--label")
    parser.add_argument("--digest")
    parser.add_argument("--request", choices=list(STAGES))
    args = parser.parse_args()
    if args.zip:
        print("exploratory", args.label, verify(args.zip, args.run, args.label, args.digest), "rows matched")
        return
    h = history()
    if args.request:
        print(json.dumps(h.request(args.request), indent=2))
        return
    print("exploratory", h.used, "runner minutes,", len(h.receipts), "archives")
    if args.archives:
        for a in h.receipts:
            path = args.archives / f"cs221m-{a['artifact']}.zip"
            n = verify(path, a["run"], a["label"], a["digest"])
            print(a["run"], a["label"], "SHA-256, status and", n, "rows matched")


if __name__ == "__main__":
    main()
