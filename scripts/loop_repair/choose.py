"""Predeclared exploratory ranking of full-reply candidates using only calibration and next words."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from . import DATA, Row, read
from .design import RULES
from .effects import ARMS


def costs(setting: str) -> tuple[int, int, int, int]:
    """Sites, physical modules, positions and actual vectors touched per prompt."""
    kind, number, turns, _, _ = setting.split(".")
    blocks = 1 + int(number)//6
    width = {"active": 1, "blocks": blocks, "both": blocks+1, "message": 4, "bank": 2}[kind]
    return len(turns), 1, 1, len(turns)*width


def calibration() -> Row:
    active = read(DATA / "calibration.json")
    extra = read(DATA / "carrier_calibration.json")
    return {"active": active["best"], **extra["by_kind"]}


def layers(chosen: Row) -> list[int]:
    eligible = set(read(RULES)["layers"])
    return sorted({r["layer"] for sites in chosen.values() for r in sites.values() if r["layer"] in eligible})


def with_boundary(chosen: Row) -> list[int]:
    """A possible extra exit layer is diagnostic only."""
    return sorted({*layers(chosen), 17})


def counts(setting: str, data: list[Row], certified: set[str]) -> Row:
    tally = {a: sum(row["arms"][a]["switch"] is True for row in data) for a in ARMS}
    changed = [r for r in data if r["med"]["category"] == "care"
               and r["every"]["category"] not in ("care", None)]
    wins = sum(r["beats_all"] is True and r["gap"] is not None and r["gap"] > 0 for r in data)
    complete = all(r["exact"] and r["random_error"] is not None and r["random_error"] <= 0.01 and
                   all(r["arms"][a]["switch"] is not None for a in ARMS) for r in data)
    passes = (complete and setting in certified and len(changed) > 0 and 2*tally["donor"] >= len(changed)
              and tally["donor"] > max(tally[a] for a in ARMS[1:]))
    return dict(setting=setting, cost=list(costs(setting)), eligible_losses=len(changed), pairs=len(data),
                control_complete=complete, calibrated=setting in certified, restored=tally,
                successes=tally["donor"], wins=wins, advances=passes)


def order(row: Row) -> tuple:
    benefit = (-row["successes"], -row["wins"])
    return ((0, row["cost"], benefit, row["setting"]) if row["advances"]
            else (1, benefit, not row["calibrated"], row["cost"], row["setting"]))


def candidates(rows: Iterable[Row], qualifying: list[str], fallback: list[str], chosen: Row) -> Row:
    certified = {sites["phrase"]["setting"] for sites in chosen.values() if sites["phrase"]["calibrated"]}
    cases = set(qualifying or fallback)
    by_site: dict[str, list[Row]] = defaultdict(list)
    allowed = set(layers(chosen)) | set(read(RULES)["flanks"]) | {6}
    for r in rows:
        if (r["pair"] in cases and r["endpoint"] == "listed" and r["position"] == "phrase"
                and r["direction"] == "forward" and int(r["setting"].split(".")[1]) in allowed):
            by_site[r["setting"]].append(r)
    if not cases or not by_site or not certified <= set(by_site):
        raise ValueError("Expected complete forward phrase grid")
    summary = []
    for setting, data in by_site.items():
        if len(data) != len(cases) or {r["pair"] for r in data} != cases:
            raise ValueError("Expected one result per case and setting")
        summary.append(counts(setting, data, certified))
    ranked = sorted(summary, key=order)
    main = ranked[0]
    # If a multisite candidate was first, always challenge it with a smaller
    # single-visit transfer. Use only one-component settings of minimum size.
    other = next((r for r in ranked if r["cost"] == [1, 1, 1, 1]), None)
    test = [main]
    if other and other["setting"] != main["setting"]:
        test.append(other)
    return dict(status="exploratory", cases=sorted(cases), fallback_only=not qualifying,
                tested=[x["setting"] for x in test], primary_advanced=bool(qualifying and main["advances"]),
                candidates=ranked)
