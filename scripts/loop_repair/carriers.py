"""Separate, exploratory non-health calibration of the remaining carrier and flank comparisons."""

from __future__ import annotations

import argparse

from . import DATA, Row, digest, encode, read
from .calibration import evaluate, priority
from .collect import preserve
from .design import RULES, cases_facts, grid
from .sweep import batches, plan_path


def extra() -> Row:
    """On the same twelve facts, with identical donors, controls and decision rule."""
    r = read(RULES)
    cases = cases_facts()
    groups = {}
    for layers, kinds in (([6], ["bank"]), (r["layers"], ["blocks", "both", "message"]),
                          (r["flanks"], ["active", "blocks", "both"])):
        settings = grid(layers, kinds, r["positions"], ["forward"])
        tasks = [(k, s) for s in settings for k in cases]
        for key, group in batches(tasks, 16).items():
            if key in groups:
                raise ValueError("Duplicate group in extension")
            groups[key] = group
    return dict(status="exploratory", rules=digest(RULES), cases=cases, groups=groups)


def family(row: Row) -> str:
    prefix = "flank_" if row["passes"] == "0" else ""
    return prefix + row["setting"].split(".")[0]


def by_kind(result: Row) -> Row:
    """One frozen setting per site and component. Never pool calibration successes."""
    out: Row = {}
    for r in sorted(result["settings"], key=priority):
        out.setdefault(family(r), {}).setdefault(r["position"], r)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evaluate", action="store_true")
    args = p.parse_args()
    plan = extra()
    preserve(plan_path("carriers"), encode(plan))
    print(len(plan["groups"]), "matched groups")
    if args.evaluate:
        result = evaluate("carriers")
        result["by_kind"] = by_kind(result)
        for kind, sites in result["by_kind"].items():
            print(kind, [(v["setting"], v["hits"], v["calibrated"]) for v in sites.values()])
        preserve(DATA / "carrier_calibration.json", encode(result))
