"""Read and validate exploratory measurements without torch or network access."""

from __future__ import annotations

import csv
import json
from math import isclose, isfinite
from pathlib import Path

from scripts.activation_patch import resolve_model

from . import COUNT, DATA, MODEL, Row, cases
from .rules import recovery
from .transfer import RERUN

COMMON = "status run commit model revision dtype case frame metric gap".split()
FIELDS = {
    RERUN: COMMON + (
        "site layer donor ref_mass changed_mass ref_length changed_length ref_span changed_span "
        "ref_starts changed_starts matches fillers filler_median barrier_share original_share insertion_share "
        "dst src_same n_same src_clean n_clean src_corrupt n_corrupt same clean corrupt recovery specific "
        "masked masked_filler masked_starts masked_filler_starts mask_max filler_mask_max checked_layers "
        "delta_barrier delta_filler removed filler_removed difference"
    ).split(),
    "stage1": COMMON + ("lengths neutral_gap kl neutral_kl flip neutral_flip cross "
                        "top_ref top_changed top_neutral starts_ref starts_changed starts_neutral "
                        "mass_ref mass_changed mass_neutral").split(),
    "stage2": COMMON + ("ref_mass changed_mass unrelated changed_span filler filler_gap filler_effect "
                        "site layer src dst ctrl remaining recovery control_remaining control").split(),
    "stage3": COMMON + "source exploratory_test draw seed heads remaining recovery".split(),
}


def write_csv(path: Path, stage: str, rows: list[Row]) -> None:
    """Write full precision, including explicit blanks for undefined ratios."""
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS[stage], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            if set(row) != set(FIELDS[stage]):
                raise ValueError(f"Wrong fields in {stage}: {set(row) ^ set(FIELDS[stage])}")
            writer.writerow(row)


def check_ratio(row: Row, remaining: str, result: str) -> None:
    gap = float(row["gap"])
    value = recovery(gap, gap - float(row[remaining]))
    if value is None:
        if row[result] != "":
            raise ValueError("Small gaps must have blank ratios")
    elif not isclose(value, float(row[result]), abs_tol=1e-10):
        raise ValueError(f"Inconsistent {result}")


def validate(stage: str, rows: list[Row]) -> None:
    """Reject duplicated measurements and arithmetic inconsistent with the recorded inputs."""
    bank = cases()
    if stage == RERUN:
        from .rerun_records import validate_rerun

        validate_rerun(rows, bank)
        return
    name, pin = resolve_model(MODEL)
    seen = set()
    for row in rows:
        cid, frame = row["case"], int(row["frame"])
        source = row.get("source", cid)
        expected = "mass" if bank[source].get("primary_count") else "KL"
        if (cid not in bank or not 1 <= frame <= COUNT or row["metric"] != expected
                or row["status"] != "exploratory" or row["model"] != name or row["dtype"] != "bfloat16"
                or row["revision"] != pin or not row["run"] or len(row["commit"]) != 40):
            raise ValueError(f"Invalid provenance for {cid} frame {frame}")
        key = (cid, frame, source, row.get("site"), row.get("layer"), row.get("exploratory_test"),
               row.get("draw"), row.get("heads") if row.get("exploratory_test") == "rank" else None)
        if key in seen:
            raise ValueError(f"Duplicate observation {key}")
        seen.add(key)
        if stage == "stage1":
            winners = []
            for arm in ("ref", "changed", "neutral"):
                top = json.loads(row[f"top_{arm}"])
                if (len(top) != 20 or len({t[0] for t in top}) != 20
                        or not all(0 <= t[2] <= 1 for t in top)
                        or any(a[2] < b[2] for a, b in zip(top, top[1:]))):
                    raise ValueError("Invalid top tokens")
                winners.append(top[0][0])
                starts = json.loads(row[f"starts_{arm}"])
                if set(starts) != set(bank[cid].get("answer_starts", [])):
                    raise ValueError("Unexpected answer vocabulary")
                if expected == "mass":
                    primary = bank[cid]["answer_starts"][:bank[cid]["primary_count"]]
                    available = [starts[s][0] for s in primary if starts[s][0] is not None]
                    if not available:
                        raise ValueError("No measurable primary answer starts")
                    p = sum(available)
                    if not isclose(p, float(row[f"mass_{arm}"]), abs_tol=2e-6):
                        raise ValueError("Named probabilities do not sum to measured mass")
            for i, (prefix, label) in enumerate((("", "changed"), ("neutral_", "neutral")), 1):
                kl = float(row[prefix + "kl"])
                gap = kl if expected == "KL" else float(row["mass_ref"]) - float(row["mass_" + label])
                if (not isfinite(kl) or kl < 0 or not isclose(gap, float(row[prefix + "gap"]), abs_tol=1e-10)
                        or int(row[prefix + "flip"]) != int(winners[0] != winners[i])):
                    raise ValueError(f"Inconsistent screen for {key}")
        else:
            check_ratio(row, "remaining", "recovery")
            if stage == "stage2" and row["site"] != "attention":
                check_ratio(row, "control_remaining", "control")
                if bank[cid]["kind"] == "insertion":
                    value = recovery(float(row["gap"]), float(row["filler_gap"]))
                    if not row["filler"] or (value is None and row["filler_effect"] != "") or (
                            value is not None and not isclose(value, float(row["filler_effect"]), abs_tol=1e-10)):
                        raise ValueError("Invalid filler control")


def read_csv(stage: str, directory: Path = DATA) -> list[Row]:
    with (directory / f"{stage}.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS[stage]:
            raise ValueError(f"Unexpected columns for {stage}")
        rows = list(reader)
    validate(stage, rows)
    return rows
