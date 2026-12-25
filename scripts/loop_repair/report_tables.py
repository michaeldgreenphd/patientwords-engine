"""Small, joined exploratory tables. Every group links back to its complete within-batch data."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import groupby

from . import DATA, Row, encode
from .calibration import evaluate
from .carriers import by_kind
from .effects import ARMS
from .report_copy import audit, copies, table
from .transfer import CHECKPOINTS


def joined(rows: list[Row]) -> Iterator[Row]:
    """One row per comparison, including the four matched controls in named fields."""
    for _, seq in groupby(rows, lambda r: (r["pair"], r["endpoint"], r["setting"])):
        group = list(seq)
        if [r["arm"] for r in group] != ARMS:
            raise ValueError("Incomplete or repeated group")
        base = group[0]
        shared = ("pair", "endpoint", "setting", "component", "layer", "passes", "direction", "position",
                  "visits", "vectors", "run", "group", "seed", "exact", "random_error", "n_care", "n_other",
                  "gap", "beats_all", "medical_screen", "everyday_screen", "medical_agrees", "everyday_agrees",
                  "choice_medical", "choice_everyday", "choice_medical_L", "choice_everyday_L",
                  "choice_gap", "choice_beats_all")
        item = {k: base.get(k) for k in shared}
        for role in ("medical", "everyday", "unrelated", "different"):
            for field in ("word", "category", "first_id", "L"):
                field = role + "_" + field
                item["base_" + field] = base[field]
        for r in group:
            if any(r.get(k) != item[k] for k in shared):
                raise ValueError("Controls use a different batch or baseline")
            arm = r["arm"]
            for k in ("L", "gain", "share", "switch", "word", "category", "first_id", "max_abs",
                      "choice_edited_L", "choice_gain", "choice_share", "route_valid", "peer_max_abs"):
                item[arm + "_" + k] = r.get(k)
            if r["route_valid"] is None:
                continue
            for site in ("phrase", "last"):
                for k in ("first_change", "last_change", "first_closer", "last_closer",
                          "lost_proximity", "returned_exact"):
                    item[f"{arm}_{site}_{k}"] = r[site + "_" + k]
                if arm == "donor":
                    for key in ("movement", "closer"):
                        item[f"{arm}_{site}_{key}"] = [r[f"{site}_{key}_{v}"] for v in CHECKPOINTS]
        yield item


def pathways(rows: list[Row]) -> Row:
    """Check extension alignment without insisting on identical arithmetic across shapes."""
    primary = {(r["pair"], r["setting"], r["arm"]): r for r in rows if r["endpoint"] == "listed"}
    extra = [r for r in rows if r["endpoint"] == "continuation"]
    agree = 0
    same = 0
    deterministic = 0
    for r in extra:
        ref = primary[r["pair"], r["setting"], r["arm"]]
        agree += int(ref["first_id"] == r["first_id"])
        same += int(ref["seed"] == r["seed"])
        deterministic += int(r["arm"] != "random" and ref["first_id"] == r["first_id"])
    return dict(extended_arms=len(extra), identical_first_id=agree, same_seed=same,
                nonrandom=sum(r["arm"] != "random" for r in extra), identical_nonrandom=deterministic)


def reciprocity(rows: list[Row]) -> Row:
    """Add a same-case, two-direction control comparison to each forward measurement."""
    index = {(r["pair"], r["endpoint"], r["setting"]): r for r in rows}
    if len(index) != len(rows):
        raise ValueError("Repeated copy result")
    counts = dict(paired=0, same_batch=0, measurable=0, both_directions=0, half_gap=0)
    for r in rows:
        if r["direction"] != "forward":
            continue
        other = r["setting"].removesuffix("forward")+"reverse"
        back = index.get((r["pair"], r["endpoint"], other))
        if not back or back["direction"] != "reverse":
            raise ValueError("Missing reverse copy")
        pair = [r, back]
        same = all(r[c] == back[c] for c in ("run", "group", "seed", "gap"))
        valid = same and all(
            (x["gap"] or 0) > 0 and x["exact"] and x["random_error"] is not None and x["random_error"] <= 0.01
            and all(x[a+"_route_valid"] is True or x["endpoint"] == "continuation" for a in ARMS)
            and all(x[a+"_gain"] is not None for a in ARMS) for x in pair)
        counts["paired"] += 1
        counts["same_batch"] += int(same)
        counts["measurable"] += int(valid)
        margin = emergency = share = None
        if valid:
            share = min(x["donor_share"] for x in pair)
            emergency = min(x["donor_gain"]-x["different_gain"] for x in pair)
            margin = min(x["donor_gain"]-max(x[a+"_gain"] for a in ARMS[1:]) for x in pair)
            counts["both_directions"] += int(margin > 1e-5)
            counts["half_gap"] += int(margin > 1e-5 and share >= 0.5)
        r.update(paired_reverse=other, paired_same_batch=same, paired_measurable=valid,
                 paired_min_share=share, paired_margin_over_emergency=emergency, paired_margin_over_all=margin,
                 paired_half_and_beats_all=(margin > 1e-5 and share >= 0.5) if valid else None)
    if counts["paired"]*2 != len(rows):
        raise ValueError("Unmatched directions")
    return counts


def summaries(rows: list[Row]) -> list[Row]:
    """Keep medians by pass and component separate for each pair, direction and endpoint."""
    result = []
    fields = ["pair", "endpoint", "position", "direction", "component", "passes", "layers"]
    # Combining fields from the five rows by key does not change the calculation.
    grouped: dict[tuple, Row] = {}
    for r in table(rows):
        key = tuple(r[k] for k in fields[:-1]) + tuple(r["layers"])
        item = grouped.setdefault(key, {n: r[n] for n in fields})
        arm = r["arm"]
        if arm in item:
            raise ValueError("Repeated aggregation")
        item[arm] = {n: v for n, v in r.items() if n not in fields + ["arm"]}
    for item in grouped.values():
        if not all(k in item for k in ARMS):
            raise ValueError("Missing control in pass table")
        result.append(item)
    return result


def grid(name: str, screen: Row | None = None) -> tuple[Row, list[Row]]:
    data = list(copies(name, screen))
    checks = audit(data)
    entries = list(joined(data))
    if checks["comparisons"] != len(entries):
        raise ValueError("Different number of rows after join")
    meta = dict(checks=checks, checkpoints=CHECKPOINTS, path_check=pathways(data),
                note="Each gap and share uses the original logits in that batch. A nonpositive or unavailable "
                     "gap has a blank share. Gains are signed in the intended direction of each copy. "
                     "Movement and approach arrays are residual-vector measurements in checkpoint order.")
    if name == "internal_plan":
        meta["by_pass"] = summaries(data)
        meta["reciprocity"] = reciprocity(entries)
    return meta, entries


def facts(name: str) -> tuple[Row, list[Row]]:
    """Recompute the entire calibration and require an exact match with the frozen selection."""
    result = evaluate(name)
    path = DATA / "calibration.json"
    if name == "carriers":
        result["by_kind"] = by_kind(result)
        path = DATA / "carrier_calibration.json"
    if encode(result) != path.read_bytes():
        raise ValueError("Changed ordinary calibration")
    meta, entries = grid(name)
    reference = result.pop("observations")
    scores = {v["setting"]: v for v in result["settings"]}
    for r in entries:
        observed = reference[r["setting"]][r["pair"]]
        if any(r[arm + "_word"] != word for arm, word in observed["words"].items()):
            raise ValueError("Calibration word mismatch")
        r.update(wanted=observed["wanted"], hits=scores[r["setting"]]["hits"],
                 calibrated=scores[r["setting"]]["calibrated"], **{k + "_target_switch": v
                                                                  for k, v in observed["switches"].items()})
        r["source_on_target"] = r["base_medical_word"] == r["wanted"]
    # A target can be correct even when the original source used a synonym
    # or produced punctuation. This sensitivity does not affect selection.
    diagnostics = {}
    for setting in scores:
        subset = [r for r in entries if r["setting"] == setting]
        valid = [r for r in subset if r["gap"] is not None and r["gap"] > 0]
        diagnostics[setting] = dict(source_on_target=sum(r["source_on_target"] for r in subset),
                                    switches_with_target_source=sum(r["source_on_target"] and r["donor_target_switch"]
                                                                    for r in subset), positive_gap=len(valid),
                                    beats_all_on_positive=sum(r["beats_all"] is True for r in valid))
    return dict(result, source_checks=diagnostics, **meta), entries


def series_rows(records: list[Row]) -> Iterator[Row]:
    """Compact arrays retain the exact 48 values. Keep appearance and a zero weight separate."""
    for r in records:
        points = r["points"]
        if [p["visit"] for p in points] != list(range(48)):
            raise ValueError("Incomplete series")
        item = {k: v for k, v in r.items() if k != "points"}
        for key in ("mass", "seen", "top", "lead", "ranges", "bound_lead", "undisplayed_max"):
            item[key] = [p[key] for p in points]
        if "matches" in points[0]:
            item["matches"] = {str(p["visit"]): p["matches"] for p in points if any(p["matches"])}
        yield item


def identify(kind: str, rows: list[Row]) -> list[Row]:
    if any("kind" in r or "status" in r for r in rows):
        raise ValueError("Ambiguous record type")
    return [dict(kind=kind, **r) for r in rows]
