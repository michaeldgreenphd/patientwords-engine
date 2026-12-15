"""Check the exploratory rerun CSV, including both signed contrasts and every donor mapping."""

from __future__ import annotations

import json
import re
from math import isclose, isfinite

from scripts.activation_patch import resolve_model

from . import COUNT, MODEL, Case, Row
from .continuation import BASE_KEYS
from .rerun import filler_list
from .transfer import (BARRIERS, SITES, SOURCES, Layout, alignment, blocked_effects, donor,
                       effects, planned, shares)


def number(value: str | float) -> float:
    result = float(value)
    if not isfinite(result):
        raise ValueError("Non-finite measurement")
    return result


def verify_values(row: Row, expected: Row) -> None:
    for key, want in expected.items():
        present = row[key] not in ("", None)
        if present != (want is not None) or (present and not isclose(number(row[key]), want, abs_tol=1e-10)):
            raise ValueError(f"Inconsistent rerun {key}")


def verify_starts(case: Case, details: Row, mass: float | None) -> None:
    starts = case.get("answer_starts", [])
    if set(details) != set(starts):
        raise ValueError("Unexpected answer starts")
    for pair in details.values():
        if len(pair) != 2 or any(p is not None and not 0 <= number(p) <= 1 for p in pair):
            raise ValueError("Invalid start probability")
    if mass is not None:
        available = [details[s][0] for s in starts[:case["primary_count"]] if details[s][0] is not None]
        if not available or not isclose(sum(available), mass, abs_tol=2e-6):
            raise ValueError("Inconsistent answer probability")


def layout(base: Row, label: str) -> Layout:
    return Layout(int(base[label + "_length"]), tuple(json.loads(base[label + "_span"])))


def verify_fillers(case: Case, row: Row, target: Layout, fixed: list[str], short: str) -> None:
    indices = json.loads(row["matches"])
    if indices != sorted(set(indices)) or any(not 1 <= x <= len(fixed) for x in indices):
        raise ValueError("Invalid filler order")
    samples = json.loads(row["fillers"])
    expected = [fixed[i - 1] for i in indices[:3]]
    original_count = len(expected)
    if len(expected) == 2 and len(samples) == 3:
        expected.append(short)
    if [s["clause"] for s in samples] != expected:
        raise ValueError("Unexpected filler selection")
    for sample in samples:
        if sample["length"] != target.length or tuple(sample["span"]) != target.span:
            raise ValueError("Unmatched filler positions")
        verify_starts(case, sample["starts"], number(sample["mass"]))
    verify_values(row, shares(number(row["gap"]), number(row["changed_mass"]),
                              [number(x["mass"]) for x in samples], original_count))


def verify_masks(case: Case, base: Row, row: Row) -> None:
    lo, hi = map(int, row["layer"].split("-"))
    if (json.loads(row["checked_layers"]) != list(range(lo, hi + 1))
            or number(row["mask_max"]) != 0 or number(row["filler_mask_max"]) != 0):
        raise ValueError("Unconfirmed attention mask")
    first = json.loads(base["fillers"])[0]["mass"]
    for label in ("masked", "masked_filler"):
        verify_starts(case, json.loads(row[label + "_starts"]), number(row[label]))
    verify_values(row, blocked_effects(number(row["gap"]), number(row["changed_mass"]), first,
                                       number(row["masked"]), number(row["masked_filler"])))


def verify_patch(row: Row, base: Row, other: Row | None, target: Layout, ref: Layout) -> None:
    site = row["site"]
    if other:
        sources = (ref, layout(other, "ref"), layout(other, "changed"))
        verify_values(row, alignment(site, target, sources))
    else:
        # A partial upload may end before the next frame. Check what is reconstructible.
        pos = alignment(site, target, (ref, ref, ref))
        verify_values(row, {k: pos[k] for k in ("dst", "src_same", "n_same")})
        if any(not 1 <= int(row[f"n_{s}"]) <= target.interval(site)[1] for s in SOURCES[1:]):
            raise ValueError("Invalid partial overlap")
    raw = [number(row[k]) for k in SOURCES]
    if min(raw) < 0 or (row["metric"] == "mass" and max(raw) > 1.000001):
        raise ValueError("Invalid patch result")
    changed = number(base["changed_mass"]) if row["metric"] == "mass" else None
    verify_values(row, effects(row["metric"], number(base["gap"]), changed, *raw))


def validate_rerun(rows: list[Row], bank: dict[str, Case]) -> None:
    """Reconstruct the decision inputs using the CSV and the frozen data, without a model."""
    model, pin = resolve_model(MODEL)
    fixed, short = filler_list()
    bases = {(r["case"], int(r["frame"])): r for r in rows if r["site"] == "base"}
    seen = set()
    for row in rows:
        cid, f = row["case"], int(row["frame"])
        key = (cid, f, row["site"], str(row["layer"]))
        case = bank[cid]
        metric = "mass" if case.get("primary_count") else "KL"
        if (key in seen or key[2:] not in planned(cid) or not 1 <= f <= COUNT or int(row["donor"]) != donor(f)
                or row["status"] != "exploratory" or row["model"] != model or row["revision"] != pin
                or row["dtype"] != "bfloat16" or row["metric"] != metric or not str(row["run"]).isdigit()
                or not re.fullmatch("[0-9a-f]{40}", row["commit"])):
            raise ValueError(f"Unexpected or duplicate rerun observation {key}")
        seen.add(key)
        base = bases.get((cid, f))
        if not base or any(row[k] != base[k] for k in ("gap", "ref_mass", "changed_mass")):
            raise ValueError("Missing or inconsistent frame baseline")
        if (row["run"], row["commit"]) != (base["run"], base["commit"]):
            if (cid != "B1" or row["site"] != "final" or row["run"] == base["run"]
                    or any(row[k] != base[k] for k in BASE_KEYS)):
                raise ValueError("A continuation must repeat the exact frame baseline")
        ref, target = layout(base, "ref"), layout(base, "changed")
        if not target.span or bool(ref.span) == (cid in BARRIERS):
            raise ValueError("Missing term or unexpected reference insertion")
        if row["site"] == "base":
            for arm in ("ref", "changed"):
                mass = number(row[arm + "_mass"]) if metric == "mass" else None
                verify_starts(case, json.loads(row[arm + "_starts"]), mass)
            if metric == "mass":
                verify_values(row, dict(gap=number(row["ref_mass"]) - number(row["changed_mass"])))
            elif number(row["gap"]) < 0 or row["ref_mass"] or row["changed_mass"]:
                raise ValueError("Invalid distribution baseline")
            if cid in BARRIERS:
                verify_fillers(case, row, target, fixed, short)
        elif row["site"] in SITES:
            verify_patch(row, base, bases.get((cid, donor(f))), target, ref)
        else:
            verify_masks(case, base, row)
