"""Audit the exploratory bridge ledger, status files and original worker archives."""

from __future__ import annotations

import argparse
from pathlib import Path

from .. import Row
from ..followups import CASES
from ..followups.audit import read_archive
from ..lessons import audit as original
from ..lessons import read_rows
from . import ROOT, existing, record, runtime


def rows_for(req: Row) -> list[Row]:
    if not req["partial"]:
        return existing(req["stage"])
    path = ROOT / "status" / f"{req['run']}-partial.csv"
    if not req["rows"] and not path.exists():
        return []
    return read_rows(path)


def verify(path: Path, run: str, digest: str, stage: str) -> int:
    """Verify GitHub's digest, the full worker status and every row in the supplied zip."""
    if stage not in runtime.LIMITS or not run.isdigit():
        raise ValueError("Unexpected run or stage")
    worker, raw = read_archive(path, digest, stage)
    req = record(run, "request")
    if (worker != record(run, f"cs-{stage}") or worker["commit"] != req["commit"] or len(raw) != req["rows"]
            or any(r["run"] != run or r["stage"] != stage for r in (req, worker))
            or any(r["run"] != run or r["commit"] != req["commit"] for r in raw)):
        raise ValueError("Unmatched archive, status or request")
    saved = rows_for(req)
    original.compare(saved, raw)
    if not req["partial"] or run == runtime.TIMED or (stage == "replies" and worker.get("batches")):
        runtime.validate(stage, saved, worker, partial=stage == "replies" and req["partial"])
    return len(raw)


def check_index() -> list[Row]:
    """Check costs and coverage locally, including charges for unsuccessful attempts."""
    runtime.prior.check_inputs()
    jobs = existing("jobs")
    before = runtime.reservations(jobs)
    receipts = []
    expected = set()
    complete = set()
    clock = False
    for job in jobs:
        if job["role"] != "worker":
            continue
        run, stage = job["run"], job["stage"]
        names = ["request", f"cs-{stage}", "archive"]
        req, worker, receipt = [record(run, k) for k in names]
        expected.update(f"{run}-{k}.json" for k in names)
        rows = rows_for(req)
        if (req["study"] != ROOT.name or req["case_ids"] != list(CASES)
                or req["minutes_before"] != before[run] or req["timeout"] != runtime.limit(stage, before[run])
                or worker["outcome"] != job["outcome"] or worker["commit"] != req["commit"]
                or worker.get("timeout") != req["timeout"]
                or req["partial"] != bool(req["missing"] or req["failed"] or worker.get("stopped_for_upload"))
                or (worker.get("method_passed") and worker.get("seeds") != req["seeds"])
                or worker["item"] != dict(label=f"cs-{stage}", ids=list(CASES), dtype="bfloat16")
                or any(x["status"] != "exploratory" or x["run"] != run or x["stage"] != stage
                       or x["rows"] != len(rows) for x in (req, worker, receipt))
                or any(r["run"] != run or r["commit"] != req["commit"] for r in rows)
                or stage in complete or (stage == "replies" and not clock)):
            raise ValueError("Run, request, ledger or measurement mismatch")
        if rows or not req["partial"]:
            original.validate_record(req, worker, receipt, rows)
        if not req["partial"] or run == runtime.TIMED or (stage == "replies" and worker.get("batches")):
            runtime.validate(stage, rows, worker, partial=stage == "replies" and req["partial"])
            if stage == "timing":
                clock = worker["method_passed"]
        if req["partial"]:
            if rows:
                expected.add(f"{run}-partial.csv")
        else:
            complete.add(stage)
        receipts.append(receipt)
    if (not receipts or len({x["artifact"] for x in receipts}) != len(receipts)
            or {p.name for p in (ROOT / "status").iterdir()} != expected
            or {p.stem for p in ROOT.glob("*.csv")} != {"jobs", *complete}
            or runtime.spent() != sum(int(j["used"]) for j in jobs)):
        raise ValueError("Missing or unaccounted files or job costs")
    return receipts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, help="Folder with cs221m-<artifact id>.zip for each worker")
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--run")
    parser.add_argument("--stage", choices=runtime.LIMITS)
    parser.add_argument("--digest")
    args = parser.parse_args()
    single = args.zip, args.run, args.digest, args.stage
    if any(single):
        if not all(single) or args.archives:
            parser.error("Supply --zip, --run, --digest and --stage together")
        print(f"exploratory {args.run} · {verify(*single)} rows matched")
        return
    index = check_index()
    print(f"exploratory · {len(index)} workers accounted for · {runtime.spent()} minutes")
    if args.archives:
        for r in index:
            path = args.archives / f"cs221m-{r['artifact']}.zip"
            n = verify(path, r["run"], r["digest"], r["stage"])
            print(f"exploratory {r['run']} · hash, status and {n} rows matched")


if __name__ == "__main__":
    main()
