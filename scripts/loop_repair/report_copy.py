"""Explore the fate of each aligned copy. Retain the original comparison and all four controls."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from statistics import median

from . import Row, place, read
from .choose import costs
from .design import writers
from .effects import ARMS, measure, share
from .persistence import check, visits
from .sweep import plan_path, results


def arm_rows(m: Row, records: list[Row], screen: Row | None = None) -> Iterator[Row]:
    """One line per copy. Repeated baselines are the ones in that particular batch."""
    k, s = m["pair"], m["setting"]
    rows = [r for r in records if r["label"][:2] == [k, s]]
    if [r["label"][2] for r in rows] != ARMS:
        raise ValueError("Missing arm")
    base = {n: v for n, v in m.items() if not isinstance(v, dict)}
    start = visits(s)
    base.update(visits=start, phases=[place(v)[0] for v in start], vectors=costs(s)[-1])
    for field, prefix in (("med", "medical"), ("every", "everyday"),
                          ("unrelated_base", "unrelated"), ("different_base", "different")):
        ref = m[field]
        base.update({prefix + "_" + name: ref[name] for name in ("word", "category", "L", "first_id")})
        if screen and field in ("med", "every") and m["endpoint"] == "listed":
            shown = screen[k][prefix + "_word"]
            base[prefix + "_screen"] = shown
            base[prefix + "_agrees"] = ref["word"] == shown if ref["word"] and shown else None
    for record in rows:
        arm = record["label"][2]
        r = dict(base, arm=arm, **m["arms"][arm])
        if "peer_max_abs" in record:
            if s.startswith("bank."):
                expected = [k, writers(s)[0], arm]
            elif s.startswith("both.23.0.last."):
                roles = {"donor": int(s.endswith(".reverse")), "self": int(s.endswith(".forward")),
                         "unrelated": 2, "different": 3}
                expected = [k, "base", roles[arm]]
            else:
                raise ValueError("Unexpected identity check")
            if record["peer"] != expected or not any(v["label"] == expected for v in records):
                raise ValueError("Paired output missing from the same batch")
            r.update(peer_max_abs=record["peer_max_abs"])
        if "route" in record:
            r.update(check(s, arm, record["route"]))
            r["route_valid"] = r["phrase_unchanged_check"] and r["last_unchanged_check"]
        else:
            r["route_valid"] = None
        yield r


def choice_changes(k: str, s: str, labels: list[Row], batch: Row) -> Row:
    """Supplementary, never used in candidate choice. Same batch, first-step logits only."""
    if not labels:
        return {}
    first, second = labels
    positions = [batch["watch"].index(t["id"]) for t in labels]
    scores = {}
    for r in batch["rows"]:
        key, setting, arm = r["label"]
        if key == k and setting in ("base", s):
            logits = r["logits"][0]
            scores[arm] = logits[positions[0]] - logits[positions[1]]
    reverse = s.endswith(".reverse")
    f, e = scores[0], scores[1]
    effects = {a: share(f, e, scores[a], reverse) for a in ARMS}
    wins = effects["donor"]["gain"] > max(effects[a]["gain"] for a in ARMS[1:]) + 1e-5
    return {a: dict(choice_medical=first["token"], choice_everyday=second["token"],
                    choice_medical_L=f, choice_everyday_L=e, choice_edited_L=scores[a], choice_beats_all=wins,
                    **{"choice_" + n: x for n, x in effects[a].items()}) for a in ARMS}


def copies(name: str, screen: Row | None = None, partial: bool = False) -> Iterator[Row]:
    plan = read(plan_path(name))
    for run, group, data, block in results(name, partial):
        extra = plan["groups"][group].get("space", False)
        for record in block["rows"]:
            k, s, arm = record["label"]
            if arm == "donor":
                case = plan["cases"][k]
                measured = measure(k, s, case, data, block, extra)
                measured.update(run=run, group=group, seed=block["seed"])
                changes = choice_changes(k, s, case.get("choice", []), block) if not extra else {}
                for row in arm_rows(measured, block["rows"], screen):
                    needs_peer = s.startswith("bank.") or (s.startswith("both.23.0.last.") and row["arm"] != "random")
                    if name == "internal_plan" and needs_peer and "peer_max_abs" not in row:
                        raise ValueError("Missing within-batch output check")
                    yield dict(row, **changes.get(row["arm"], {}))


def route_counts(rows: Iterable[Row]) -> Row:
    """Distinguish distance, retention, final probability changes and complete word switches."""
    arms: dict[str, Counter] = defaultdict(Counter)
    total = invalid = absent = non_exact = 0
    worst = 0.0
    for row in rows:
        total += 1
        non_exact += int(row["arm"] == "self" and not row["exact"])
        invalid += int(row["route_valid"] is False)
        worst = max(worst, row["random_error"] or 0.0)
        if row["route_valid"] is None:
            absent += 1
            continue
        stats = arms[row["arm"]]
        stats["n"] += 1
        for site in ("phrase", "last"):
            stats[site + "_ever"] += int(row[site + "_first_change"] is not None)
            stats[site + "_remains"] += int(row[site + "_last_change"] == 47)
            stats[site + "_closer"] += int(row[site + "_last_closer"] == 47)
            stats[site + "_lost_proximity"] += int(row[site + "_lost_proximity"])
            stats[site + "_returned"] += int(row[site + "_returned_exact"])
    return dict(rows=total, non_exact_self=non_exact, invalid_routes=invalid, without_routes=absent,
                worst_relative_norm_error=worst, by_arm={k: dict(v) for k, v in arms.items()})


def table(rows: list[Row]) -> list[Row]:
    """No pooling across pairs. Sizes are counts of settings, not independent replications."""
    groups: dict[tuple, list[Row]] = defaultdict(list)
    fields = ["pair", "endpoint", "direction", "position", "component", "passes", "arm"]
    for r in rows:
        groups[tuple(r[x] for x in fields)].append(r)
    output = []
    for key, cell in sorted(groups.items()):
        shares = [r["share"] for r in cell if r["share"] is not None]
        gains = [r["gain"] for r in cell if r["gain"] is not None]
        switches = [r["switch"] for r in cell if r["switch"] is not None]
        label = dict(zip(fields, key, strict=True))
        if label["passes"] == "0":
            # Flanks have different roles. Never combine the opening with the closing.
            for r in cell:
                output.append(single_row(label, r))
            continue
        layers = sorted(r["layer"] for r in cell)
        if len(layers) != len(set(layers)):
            raise ValueError("Repeated copy setting")
        output.append(dict(label, layers=layers, cells=len(cell), positive_gaps=len(shares),
                           median_share=median(shares) if shares else None,
                           median_gain=median(gains) if gains else None, switches=sum(switches) if switches else None,
                           scorable=len(switches), strict_wins=wins(cell)))
    return output


def wins(cell: list[Row]) -> int | None:
    valid = [r for r in cell if r["arm"] == "donor" and r["gap"] is not None and r["gap"] > 0
             and r["beats_all"] is not None]
    return sum(r["beats_all"] for r in valid) if valid else None


def single_row(label: Row, r: Row) -> Row:
    return dict(label, layers=[r["layer"]], cells=1, positive_gaps=int(r["share"] is not None),
                median_share=r["share"], median_gain=r["gain"],
                switches=int(r["switch"]) if r["switch"] is not None else None,
                scorable=int(r["switch"] is not None), strict_wins=wins([r]))


def audit(rows: list[Row]) -> Row:
    """Every intended transfer must have a full set of matched comparisons."""
    meta = route_counts(rows)
    comparisons: dict[tuple, list[str]] = defaultdict(list)
    outcomes: dict[str, set[tuple]] = defaultdict(set)
    for r in rows:
        key = r["pair"], r["endpoint"], r["setting"]
        comparisons[key].append(r["arm"])
        if r["endpoint"] == "listed":
            outcomes[r["pair"]].add((r["medical_word"], r["everyday_word"]))
    if not comparisons or any(t != ARMS for t in comparisons.values()):
        raise ValueError("Unbalanced or duplicated controls")
    meta["comparisons"] = len(comparisons)
    meta["listed_without_routes"] = sum(r["endpoint"] == "listed" and r["route_valid"] is None for r in rows)
    meta["baselines"] = {k: sorted(v, key=str) for k, v in outcomes.items()}
    return meta
