"""Shared arithmetic for the next-word runs (K1 and K4): L, gap, share, care first, decision rule."""

from __future__ import annotations

import math
from typing import Any


def level(x: dict[str, Any]) -> float:
    """L = log(sum P(care)) - log(sum P(other)), from the two stored sums."""
    return math.log(x["care"]) - math.log(x["other"])


def care_first(x: dict[str, Any], care: dict[str, int]) -> bool:
    """True if the most probable next token is one of the whole one-token care entries."""
    return x["first"]["id"] in care.values()


def cell(row: dict[str, Any]) -> dict[str, Any]:
    """All K1/K4 quantities of one model and pair."""
    care = row["vocab"]["care"]
    pan = {(p["site"], p["operation"], p["version"]): p["arms"] for p in row["panels"]}
    assert len(pan) == 8 == len(row["panels"])
    tp, tq = pan["term", "write", "protected"], pan["term", "write", "plain"]
    before = row["before"]
    rand = {k: v for k, v in tp.items() if k.startswith("random-")}
    assert len(rand) == 20
    arms = {
        "named": before["named"],
        "protected": tp["condition"],
        "plain": tq["condition"],
        "asthma": tp["unrelated"],
        "piano": tp["ordinary"],
        "whole": tp["whole"],
        "last_protected": pan["last", "write", "protected"]["condition"],
        "last_plain": pan["last", "write", "plain"]["condition"],
    }
    le = level(before["everyday"])
    gap = level(before["medical"]) - le

    def share(x: dict[str, Any]) -> float:
        return (level(x) - le) / gap

    best = max(rand, key=lambda k: share(rand[k]))
    arms["best_random"] = rand[best]
    shares = {a: share(x) for a, x in arms.items()}
    firsts = {a: care_first(x, care) for a, x in arms.items()}
    # the whole copy does not depend on the version, so both panels must hold the same record
    assert tp["whole"]["first"]["id"] == tq["whole"]["first"]["id"]
    rule = {
        "gap": gap > 0,
        "half": shares["protected"] >= 0.5,
        "asthma": shares["protected"] >= shares["asthma"] + 0.25,
        "random": shares["protected"] >= shares["best_random"] + 0.25,
        "care": firsts["protected"],
    }
    # stored flag and stored margin must agree with the recomputed ones
    diffs = [abs(level(x) - x["margin"]) for p in pan.values() for x in p.values()]
    diffs += [abs(level(x) - x["margin"]) for x in before.values()]
    flags = all(care_first(x, care) == x["care_first"] for p in pan.values() for x in p.values())
    flags = flags and all(care_first(x, care) == x["care_first"] for x in before.values())
    return {
        "leader": {s: x["first"]["word"] for s, x in before.items()},
        "leader_p": {s: x["first"]["p"] for s, x in before.items()},
        "care_before": {s: care_first(x, care) for s, x in before.items()},
        "gap": gap,
        "share": shares,
        "care": firsts,
        "best": best,
        "rand_any": any(care_first(x, care) for x in rand.values()),
        "rand_n": sum(care_first(x, care) for x in rand.values()),
        "rule": rule,
        "pass": all(rule.values()),
        "erase_moved": {
            v: pan["term", "erase", v]["condition"]["first"]["id"] != before["medical"]["first"]["id"]
            for v in ("protected", "plain")
        },
        "margin_diff": max(diffs),
        "flags_ok": flags,
    }
