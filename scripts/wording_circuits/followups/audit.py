"""Verify exploratory job costs, worker provenance and every field against the original downloads."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

from .. import Row
from ..lessons import audit as original
from ..lessons import read_rows
from . import CASES, ROOT, existing, runtime


def record(run: str, suffix: str) -> Row:
    return json.loads((ROOT / "status" / f"{run}-{suffix}.json").read_bytes())


def rows_for(request: Row) -> list[Row]:
    if request["partial"]:
        path = ROOT / "status" / f"{request['run']}-partial.csv"
        if not request["rows"] and not path.exists():
            return []
        return read_rows(path)
    return existing(request["stage"])


def verify(path: Path, run: str, digest: str, stage: str) -> int:
    """Compare with GitHub's SHA-256 before opening the archive. Never extract it."""
    if stage not in runtime.LIMITS or not run.isdigit():
        raise ValueError("Unexpected run or test")
    worker, raw = read_archive(path, digest, stage)
    label = f"cs-{stage}"
    request = record(run, "request")
    if (worker != record(run, label) or worker["run"] != run or worker["stage"] != stage
            or request["run"] != run or request["stage"] != stage or worker["commit"] != request["commit"]
            or len(raw) != request["rows"] or any(r["run"] != run or r["commit"] != worker["commit"] for r in raw)):
        raise ValueError("Unexpected request, status or provenance")
    saved = rows_for(request)
    original.compare(saved, raw)
    if not request["partial"]:
        runtime.validate(stage, saved, worker)
    return len(raw)


def read_archive(path: Path, digest: str, stage: str) -> tuple[Row, list[Row]]:
    """Read only the two expected files after checking the digest."""
    if digest != "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError("Download hash mismatch")
    label = f"cs-{stage}"
    status, data = label + ".json", label + ".jsonl"
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) not in ({status}, {status, data}):
            raise ValueError("Unexpected contents or duplicate file")
        worker = json.loads(archive.read(status))
        raw = [json.loads(line) for line in archive.read(data).splitlines()] if data in names else []
    return worker, raw


def check_index() -> list[Row]:
    """Check the repository alone. Only --archives also reads the downloaded measurements."""
    runtime.check_inputs()
    jobs = existing("jobs")
    before = runtime.reservations(jobs)
    workers = [j for j in jobs if j["role"] == "worker"]
    observed = []
    expected_files = set()
    complete = []
    for job in workers:
        run, stage = job["run"], job["stage"]
        request, worker, archive = [record(run, k) for k in ("request", f"cs-{stage}", "archive")]
        expected_files.update(f"{run}-{k}.json" for k in ("request", f"cs-{stage}", "archive"))
        if (request["study"] != ROOT.name or request["case_ids"] != list(CASES)
                or request["minutes_before"] != before[run] or request["timeout"] != runtime.LIMITS[stage]
                or request["stage"] != stage or worker["outcome"] != job["outcome"]
                or worker["item"] != dict(label=f"cs-{stage}", ids=list(CASES), dtype="bfloat16")
                or any(r["run"] != run or r["stage"] != stage or r["status"] != "exploratory"
                       for r in (request, worker, archive))
                or not re.fullmatch("sha256:[0-9a-f]{64}", archive["digest"])
                or type(archive["artifact"]) is not int or archive["artifact"] <= 0):
            raise ValueError("Request, job and archive do not match")
        if len(complete) == len(runtime.LIMITS) or stage != list(runtime.LIMITS)[len(complete)]:
            raise ValueError("Test out of sequence")
        rows = rows_for(request)
        if len(rows) != request["rows"] or len(rows) != archive["rows"]:
            raise ValueError("Archive row count mismatch")
        if request["partial"]:
            if rows:
                expected_files.add(f"{run}-partial.csv")
        else:
            complete.append(stage)
            original.validate_record(request, worker, archive, rows)
            runtime.validate(stage, rows, worker)
        observed.append(archive)
    if (not observed or len({r["artifact"] for r in observed}) != len(workers)
            or expected_files != {p.name for p in (ROOT / "status").glob("*") if p.is_file()}
            or {p.stem for p in ROOT.glob("*.csv")} != {"jobs", *complete}
            or runtime.spent() != sum(int(j["used"]) for j in jobs)):
        raise ValueError("Missing or unaccounted worker, file or charge")
    return observed


def verify_all(folder: Path) -> int:
    """Read cs221m-<artifact id>.zip for each indexed worker, including stopped attempts."""
    total = 0
    for r in check_index():
        path = folder / f"cs221m-{r['artifact']}.zip"
        n = verify(path, r["run"], r["digest"], r["stage"])
        print(f"exploratory {r['run']} · sha256, worker status and {n} rows matched")
        total += n
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, help=verify_all.__doc__)
    parser.add_argument("--zip", type=Path)
    parser.add_argument("--run")
    parser.add_argument("--stage", choices=runtime.LIMITS)
    parser.add_argument("--digest")
    args = parser.parse_args()
    individual = args.zip, args.run, args.digest, args.stage
    if any(individual):
        if not all(individual) or args.archives:
            parser.error("Supply one --zip, --run, --digest and --stage together")
        print(f"exploratory {args.run} · {verify(*individual)} rows matched")
    elif args.archives:
        print("exploratory measurement rows verified:", verify_all(args.archives))
    else:
        print("exploratory ledger and local measurement files checked for", len(check_index()), "workers")


if __name__ == "__main__":
    main()
