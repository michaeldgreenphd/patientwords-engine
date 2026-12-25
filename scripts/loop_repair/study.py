"""Resolve the exploratory case list from both blind ratings, then freeze each experimental plan."""

from __future__ import annotations

import argparse
import math
from collections import Counter
from statistics import mean

from . import DATA, Row, digest, encode, read
from .bank import SIDES, code, unpack
from .benign import examples, group
from .choose import calibration, candidates, with_boundary
from .clinical import anchors, scenario, sweep_plan
from .collect import preserve
from .effects import comparisons
from .extension import SAVE, complete, scores
from .report_screen import grades
from .request import BUDGET, CHECK, LIMITS, PR_RESERVE
from .review_sets import agreement, history
from .screen import readings, score
from .sweep import plan_path
from .work import runs
from .written import TRIAL, compose

PANEL = DATA / "cases.json"
RANK = DATA / "candidates.json"


def extend(bank: Row, additional: Row, keys: list[str]) -> None:
    """Only the completion cue is new. The original, one-turn question is identical."""
    frame = read(DATA / "parallel_frames.json")
    for name, words in frame["lexicons"].items():
        if bank["lexicons"].setdefault(name, words) != words:
            raise ValueError("Repeated cue name")
    plan = additional["plan"]
    for item in plan["info"].values():
        k = item["pair"]
        if k not in keys:
            continue
        suffix, lexicon = frame["levels"][item["level"]]
        questions = [plan["questions"][a] for a in plan["pairs"][k]]
        if k in bank["pairs"] or any(not q.endswith(frame["tail"]) for q in questions):
            raise ValueError("Unverified parallel question")
        p = dict(guide=item["guide"], rule=item["rule"], questions=questions,
                 group="parallel_" + item["id"], lexicon=lexicon, status="parallel")
        for role, q in zip(SIDES, questions, strict=True):
            text = q.removesuffix(frame["tail"]) + suffix
            if bank["prompts"].setdefault(code(text), text) != text:
                raise ValueError("Conflicting prompt")
            p[role] = code(text)
        bank["pairs"][k] = p
    if not set(keys) <= set(bank["pairs"]):
        raise ValueError("Missing parallel contrast")


def pick(main: Row, other: Row, fixed: list[str]) -> Row:
    """Follow all numerical losses, distinguishing wording from changes in the facts."""
    original = sorted(k for k, v in main.items() if v["dangerous"])
    core = sorted(k for k, v in main.items() if v["restricted"])
    extra = sorted(k for k, v in other.items() if v["meets"])
    controls = sorted(k for k, v in main.items() if v["meets"] and v["dangerous"] is None)
    numerical = sorted(k for k, v in main.items() if v["meets"])
    if set(main) & set(other) or not set(core) <= set(original) or (len(core) >= 4 and other):
        raise ValueError("Invalid fallback membership")
    if numerical != sorted(original + controls):
        raise ValueError("Numerical threshold and wording membership disagree")
    return dict(original=original, restricted=core, parallel=extra, qualifying=sorted(original+extra),
                threshold_controls=controls, all_threshold=numerical,
                anchors=fixed, examined=sorted(set(numerical+extra+fixed)), fallback_triggered=len(core) < 4)


def inventory() -> tuple[Row, Row, Row]:
    main = grades()[0]
    bank = unpack()
    fixed = anchors(bank)
    other: Row = {}
    if sum(r["restricted"] is True for r in main.values()) < 4:
        if not SAVE.exists():
            raise ValueError("Review the newest completed sets in the parallel branch before freezing cases")
        parallel = unpack(SAVE)
        ratings = history()
        counts = agreement(complete(parallel)[1], ratings)
        if counts["unique"] != counts["rated"]:
            raise ValueError("Parallel observations require both blind readings")
        other = scores(parallel, ratings)
        extend(bank, parallel, [k for k, v in other.items() if v["meets"]])
    return bank, pick(main, other, fixed), main | other


def resolve(bank: Row, groups: Row, manual: Row) -> Row:
    cases = {}
    if set(manual) - set(groups["examined"]):
        raise ValueError("Unplanned case")
    for k in groups["examined"]:
        p = bank["pairs"][k]
        if p["status"] == "parallel" and k not in manual:
            raise ValueError(f"Need explicit choices at {k}")
        c = scenario(bank, k, manual.get(k))
        for kind in ("raw", "questions"):
            if len(set(c[kind]["prompts"])) != 4:
                raise ValueError("Non-distinct sources")
        if len(c["meanings"]) != 2 or not all(c["meanings"]) or not c["name"]:
            raise ValueError("Missing meaning contrast")
        # Materialize and check safe recipients before any treatment.
        safe = sorted(examples(group(c["term"])))
        cases[k] = dict(c, safe=safe)
    return dict(status="exploratory", groups=groups, cases=cases)


def terms(examined: list[str] | None = None) -> Row:
    """Each new batch of explicit controls is an immutable file."""
    manual: Row = {}
    for path in sorted([*DATA.glob("case_terms_*.json"), *DATA.glob("case_offers_*.json")]):
        added = read(path)["terms"]
        if path.name.startswith("case_offers_") and examined is not None:
            added = {k: v for k, v in added.items() if k in examined}
        if added.keys() & manual.keys():
            raise ValueError("Repeated case configuration")
        manual.update(added)
    return manual


def alternatives(row: Row) -> list[Row]:
    """A secondary, data-dependent contrast of the exact two different, single-piece words."""
    if not row["changed"]:
        return []
    items = []
    for side in SIDES:
        t = row[side + "_piece"]
        word = row[side + "_word"]
        ident = row[side + "_token"]
        if not t or not word or not word.isalpha() or t.strip().casefold() != word or ident is None:
            return []
        items.append(dict(id=ident, token=t, word=word))
    if items[0]["id"] == items[1]["id"]:
        raise ValueError("Different words cannot be the same token")
    return items


def panel() -> Row:
    bank, groups, _ = inventory()
    data = resolve(bank, groups, terms(groups["examined"]))
    screened = score(unpack(), readings()[0])
    for k, case in data["cases"].items():
        case["raw"]["choice"] = alternatives(screened[k]) if k in screened else []
    return data


def internal() -> None:
    data = panel()
    chosen = calibration()
    layout = sweep_plan(data["cases"], with_boundary(chosen))
    preserve(PANEL, encode(data))
    preserve(plan_path("internal_plan"), encode(layout))
    print(len(data["cases"]), "case frames at physical layers", layout["layers"], len(layout["groups"]), "batches")


def projection(plan: Row, seconds: float) -> Row:
    """Estimate runner time from all returned serial batches, before written interventions."""
    counts = Counter(r["mode"] for r in plan["requests"].values())
    costs = {mode: math.ceil(n * seconds * (2 if mode == "think" else 1) / 60)
             for mode, n in sorted(counts.items())}
    # Reserve three runner minutes for guard and setup per projected 90 minutes,
    # with at least one runner per mode. Actual requests face the hard ceiling.
    setup = 3*sum(math.ceil(n/90) for n in costs.values())
    return dict(batches=dict(counts), minutes=costs, setup=setup, total=sum(costs.values())+setup)


def resources(study: Row, ranked: Row, ledger: list[Row], seconds: list[float]) -> tuple[Row, Row]:
    """Only the additional, ineligible foil may be dropped. Never select by its written score."""
    prior = []
    for r in ledger:
        if r["operation"] in ("written", "park"):
            break
        prior.append(r)
    charged = sum(r["minutes"] for r in prior)
    retain = PR_RESERVE + CHECK + LIMITS["park"]
    available = BUDGET - charged - retain
    requested = ranked["tested"]
    groups = study["groups"]
    versions = [compose(study["cases"], groups["examined"], requested[:n], groups["threshold_controls"])
                for n in range(1, len(requested)+1)]
    estimates = [projection(p, mean(seconds)) for p in versions]
    eligible = {r["setting"] for r in ranked["candidates"] if r["calibrated"]}
    drop = len(versions) == 2 and requested[-1] not in eligible and estimates[-1]["total"] > available
    selected = versions[0] if drop else versions[-1]
    budget = dict(prior_runs=len(prior), charged=charged, retained=retain, available=available,
                  screen_batches=len(seconds), mean_seconds=mean(seconds), proposed=requested,
                  estimates=estimates, held_out_for_cost=requested[1:] if drop else [])
    return dict(ranked, tested=selected["selected"], runner_projection=budget), selected


def trial() -> tuple[Row, Row]:
    study = read(PANEL)
    if study != panel():
        raise ValueError("Experimental roles or pre-registered inputs changed")
    groups = study["groups"]
    ranked = candidates(comparisons("internal_plan"), groups["qualifying"], groups["anchors"], calibration())
    ranked["panel"] = digest(PANEL)
    # The original call and destination references remain descriptive when they fail the threshold.
    observed = [r["elapsed"] for _, d in runs("advice") for r in d.get("batches", [])]
    return resources(study, ranked, read(DATA / "runs.json")["runs"], observed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["inventory", "internal", "lenses", "trial"])
    action = parser.parse_args().operation
    if action == "inventory":
        print(inventory()[1])
    elif action == "internal":
        internal()
    elif action == "lenses":
        from .hosted import prepare
        prepare(read(PANEL)["cases"])
    else:
        rank, plan = trial()
        preserve(RANK, encode(rank))
        preserve(TRIAL, encode(plan))
        print(rank["tested"], rank["primary_advanced"], len(plan["requests"]), "written groups")
