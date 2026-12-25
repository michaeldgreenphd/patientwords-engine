"""Exploratory, branch-local request and ceiling checks. Never dispatch an existing lane."""

from __future__ import annotations

import os
import re
from pathlib import Path

from . import DATA, REF, REPO, REQUEST, Row, digest, read

BUDGET = 1500
PR_RESERVE = 100
CHECK = 3
LIMITS = {"park": 4, "probe": 12, "ordinary": 16, "screen": 40,
          "lens": 220, "written": 100}
PINS = ["protocol.json", "facts.json", "harmless.json", "sourced.json"]


def pins(operation: str) -> dict[str, str]:
    files = PINS.copy()
    if operation == "screen":
        files.extend(["frames.json", "guidance.json", "inventory.json.gz", "reserve.json", "screen_plan.json", "work.json"])
    if operation == "written":
        from .text_trial import guard
        guard()
        files.extend(["copy_rules.json", "work.json", "written_plan.json", "safe_groups.json",
                      "cases.json", "selection.json", "candidates.json", "additional_safe.json",
                      "other_safe.json", "extra_controls.json"])
        files.extend(sorted(p.name for p in DATA.glob("safe_more_*.json")))
    if operation == "lens":
        from .np_read import PLANS
        work = read(DATA / "work.json")
        plan = work["plan"]
        if plan not in PLANS:
            raise ValueError("Unknown hosted plan")
        files.extend(["work.json", plan + ".json"])
        if plan == "hosted_rivals":
            from .public_trial import guard
            guard(work)
            files.extend(["written_plan.json", "cases.json", "candidates.json", "selection.json"])
        if plan == "hosted_remaining":
            files.extend(["reserve.json", "selection.json", "restricted.json", "hosted_advice.json"])
    return {p: digest(DATA / p) for p in files}


def runtime() -> None:
    """An additional guard for the network entry points."""
    for key, value in {
        "GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": REPO, "GITHUB_REF": REF,
        "GITHUB_EVENT_NAME": "push", "GITHUB_RUN_ATTEMPT": "1",
    }.items():
        if os.environ.get(key) != value:
            raise ValueError("Refused outside the first branch push attempt")
    event = read(Path(os.environ["GITHUB_EVENT_PATH"]))
    if (event["created"] is not False or event["deleted"] is not False or event["ref"] != REF
            or event["repository"]["visibility"] != "public" or event["repository"]["full_name"] != REPO
            or event["after"] != os.environ["GITHUB_SHA"]):
        raise ValueError("Unexpected push context")


def validate(row: Row, ledger: Row) -> tuple[str, int]:
    if set(row) != {"status", "operation", "minutes", "nonce", "pins", "accounted"} or row["status"] != "exploratory":
        raise ValueError("Unknown request")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,49}", row["nonce"]):
        raise ValueError("Invalid request ID")
    op = row["operation"]
    minutes = row["minutes"]
    if type(minutes) is not int or not 4 <= minutes <= LIMITS[op]:
        raise ValueError("Unexpected time limit")
    if row["pins"] != pins(op):
        raise ValueError("Changed inputs")
    if ledger["status"] != "exploratory" or row["accounted"] != digest(DATA / "runs.json"):
        raise ValueError("Run ledger does not match")
    prior = ledger["runs"]
    if any(r.get("operation") == "park" for r in prior):
        raise ValueError("Study closed")
    if any(r["id"] == 51709648899 for r in prior) and op not in ("lens", "park"):
        raise ValueError("NDIF operations ended")
    if len({r["id"] for r in prior}) != len(prior) or any(
        type(r["minutes"]) is not int or r["minutes"] < 0 or r["nonce"] == row["nonce"] for r in prior
    ):
        raise ValueError("Invalid or repeated reservation")
    if sum(r["minutes"] for r in prior) + minutes + CHECK + PR_RESERVE > BUDGET:
        raise ValueError("Insufficient minutes")
    return op, minutes


def make(operation: str, minutes: int, nonce: str) -> Row:
    row = dict(status="exploratory", operation=operation, minutes=minutes, nonce=nonce,
               pins=pins(operation), accounted=digest(DATA / "runs.json"))
    validate(row, read(DATA / "runs.json"))
    return row


if __name__ == "__main__":
    runtime()
    operation, minutes = validate(read(REQUEST), read(DATA / "runs.json"))
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:
        print(f"operation={operation}\nminutes={minutes}", file=stream)
