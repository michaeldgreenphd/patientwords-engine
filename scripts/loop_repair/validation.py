"""Offline checks of every exploratory request, saved payload, time charge and immutable pin."""

from __future__ import annotations

import argparse
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from . import DATA, ROOT, Row, digest, encode, read
from .collect import check_artifact, cost, hash_bytes
from .np_read import verify_returned
from .request import BUDGET, CHECK, PR_RESERVE
from .work import runs

UPSTREAM = "f86472f456f10b9dc8899294a435978d9f278c30"


def upstream(check_git: bool = False) -> Row:
    """Keep the first valid extraction commits. Optionally verify against the final merged record."""
    from .bank import unpack
    from .landed import HOSTED
    from .reserve import from_git

    rows = {}
    for name in ("core", "next", "controls", "facts", "swaps", "replies", "fit"):
        data = unpack(HOSTED / (name + ".json.gz"))
        path = f"raw/{name}.jsonl.gz"
        rows[name] = dict(sha=data["sha"], archive_sha256=data["archive_sha256"], records=len(data["rows"]))
        if check_git and hash_bytes(from_git(UPSTREAM, path)) != data["archive_sha256"]:
            raise ValueError("Newer hosted data differ from saved inputs")
        if name == "fit":
            rows[name]["design_sha256"] = data["design_sha256"]
            if check_git and hash_bytes(from_git(UPSTREAM, "fit_sentences.json")) != data["design_sha256"]:
                raise ValueError("Hosted context design changed")
    return dict(head=UPSTREAM, files=rows, verify="python -m scripts.loop_repair.validation --upstream")


def minutes(receipt: Row) -> int:
    total = 0
    if not receipt["jobs"]:
        raise ValueError("Missing jobs")
    for row in receipt["jobs"]:
        job = dict(row, started_at=row["start"], completed_at=row["end"], run_attempt=1, status="completed")
        if cost(job) != row:
            raise ValueError("Individual runner charge changed")
        total += row["minutes"]
    if total != receipt["minutes"]:
        raise ValueError("Run charge changed")
    return total


def request(receipt: Row, prefix: Row, root: Path, check_git: bool = False) -> Row:
    """Verify each reservation against the ledger exactly as it existed on that push."""
    folder = root / "raw" / str(receipt["id"])
    req = read(folder / "request.json")
    if (digest(folder / "request.json") != receipt["request_sha256"]
            or req["accounted"] != hash_bytes(encode(prefix)) or req["nonce"] != receipt["nonce"]
            or req["operation"] != receipt["operation"] or req["status"] != "exploratory"
            or not re.fullmatch("[0-9a-f]{40}", receipt["commit"])):
        raise ValueError("Changed reservation or ledger history")
    charged = sum(r["minutes"] for r in prefix["runs"])
    if charged + req["minutes"] + CHECK + PR_RESERVE > BUDGET:
        raise ValueError("Inadequate reservation")
    pins = dict(req["pins"], **{"run_request.json": receipt["request_sha256"]})
    for key, wanted in pins.items():
        transient = key in ("work.json", "run_request.json")
        name = "request.json" if key == "run_request.json" else key
        path = (folder if transient else root) / name
        if Path(name).name != name or digest(path) != wanted:
            raise ValueError("Changed input")
        if check_git:
            original = root / key
            contents = subprocess.check_output(["git", "show", f'{receipt["commit"]}:{original.relative_to(ROOT)}'],
                                               cwd=ROOT)
            if hash_bytes(contents) != wanted:
                raise ValueError("Input differs from push")
    return req


def coverage(receipt: Row, measured: Row, work: Row, used: set[str]) -> int:
    """A failed request may have saved a verified subset. Never reacquire those entries."""
    expected, seen = set(work["keys"]), set(measured.get("rows", {}))
    if (work["operation"] != receipt["operation"] or not expected or len(expected) != len(work["keys"])
            or not seen <= expected or expected & used):
        raise ValueError("Unknown or repeated reading")
    if receipt["conclusion"] == "success" and measured["outcome"] == "complete" and seen != expected:
        raise ValueError("Successful job missing observations")
    used.update(seen)
    return len(seen)


def ledger(check_git: bool = False) -> Row:
    data = read(DATA / "runs.json")
    prefix = dict(status="exploratory", runs=[])
    receipts = data["runs"]
    if (data["status"] != "exploratory"
            or any(len({r[key] for r in receipts}) != len(receipts) for key in ("id", "commit", "nonce"))):
        raise ValueError("Repeated request")
    jobs = [j["id"] for r in receipts for j in r["jobs"]]
    if len(jobs) != len(set(jobs)):
        raise ValueError("Repeated job")
    total = failures = 0
    records: dict[int, Row] = {}
    for r in receipts:
        request(r, prefix, DATA, check_git)
        total += minutes(r)
        check_artifact(r)
        if r["conclusion"] != "success":
            failures += r["minutes"]
        records[r["id"]] = dict(id=r["id"], commit=r["commit"], nonce=r["nonce"],
                                operation=r["operation"], minutes=r["minutes"], conclusion=r["conclusion"],
                                artifact=bool(r["artifact"]))
        prefix["runs"].append(r)
    if prefix != data or total > BUDGET:
        raise ValueError("Ledger or budget mismatch")
    used: dict[str, set[str]] = defaultdict(set)
    for op in sorted({r["operation"] for r in receipts}):
        for ident, d in runs(op):
            row = records[ident]
            receipt = next(r for r in receipts if r["id"] == ident)
            if d["outcome"] != receipt["artifact"]["outcome"] or d["status"] != "exploratory":
                raise ValueError("Unmatched payload")
            row.update({k: d.get(k) for k in ("outcome", "exception", "phase", "model", "python", "client", "server_packages",
                                               "hub_revision", "server_revision", "precision", "revision")})
            row["transport_timeouts"] = d.get("transport_timeouts", [])
            row["read_timeouts"] = d.get("read_timeouts", [])
            row["disconnections"] = d.get("disconnections", [])
            row["unsuccessful"] = d.get("unsuccessful", {})
            row["maximum_in_flight"] = d.get("maximum_in_flight", 1)
            path = DATA / "raw" / str(ident) / "work.json"
            if path.exists():
                work = read(path)
                if op == "lens" and d.get("plan"):
                    verify_returned(work, d)
                    row["public_attempts"] = len(d["attempts"])
                row.update(plan=work.get("plan"), requested=len(work["keys"]),
                           returned=coverage(receipt, d, work, used[op]))
    return dict(status="exploratory", checks="local records", jobs=len(jobs), charged=total,
                failed_minutes=failures, run_count=len(receipts), runs=list(records.values()),
                readings={k: len(v) for k, v in used.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", action="store_true", help="Also require the original pushed commits locally")
    parser.add_argument("--upstream", action="store_true", help="Also check original source bytes at PR 221 head")
    options = parser.parse_args()
    if options.upstream:
        print(upstream(True))
    summary = ledger(options.git)
    print({k: v for k, v in summary.items() if k != "runs"})
