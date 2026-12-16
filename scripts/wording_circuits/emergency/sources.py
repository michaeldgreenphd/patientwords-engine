"""Rebuild the exploratory comparison from six public, hand-authored sources only."""

from __future__ import annotations

import argparse
import json
import random
from decimal import Decimal
from pathlib import Path

from .. import MODEL, Row
from ..readout import compact
from . import CASES, CONTROLS, POSITIVES, ROOT, bank, digest, inputs, sync, table

# A fixed allowlist is checked before any source or result file can be opened.
STEMS = tuple("agscen_" + part for part in (
    "20261108", "r5_20261108", "r6_20261109", "r7_20261109", "r7b_20261109", "scale_20261108"))
FIELDS = ("status case arm source part part_sha256 model prompt target target_probability "
          "visible_mass recorded_count top5").split()


def source_path(stem: str, repo: Path) -> Path:
    if stem not in STEMS:
        raise ValueError("Only the fixed public hand-authored stems are allowed")
    path = repo / "data/simulated" / f"{stem}.json"
    if path.resolve() != path or digest(path) != inputs()["source_sha256"][stem]:
        raise ValueError("Source differs from the fixed public file")
    return path


def archive(repo: Path) -> dict[str, Row]:
    """Check each global index against the original text before selecting any pairs."""
    result: dict[str, Row] = {}
    for stem in STEMS:
        pairs = json.loads(source_path(stem, repo).read_bytes())
        root = repo / "trace_out" / stem
        if root.resolve() != root:
            raise ValueError("Unexpected result directory")
        for path in sorted(root.glob("batch_summary.part_*.json")):
            if path.is_symlink():
                raise ValueError("Unexpected result file")
            part = json.loads(path.read_bytes())
            if part["graph_model"] != MODEL or part["backend"] != "hosted" or not part["completed"]:
                raise ValueError(f"Unexpected hosted source {path}")
            for row in part["results"]:
                index = row["index"]
                key = f"{stem}#{index}"
                if key in result or not 1 <= index <= len(pairs):
                    raise ValueError(f"Duplicate or invalid source {key}")
                pair = pairs[index-1]
                if row["prompts"] != {"clinical": pair["top_prompt"], "patient": pair["bottom_prompt"]}:
                    raise ValueError(f"Source prompt mismatch in {key}")
                result[key] = dict(pair=pair, row=row, part=path.name, sha=digest(path))
        if any(f"{stem}#{i}" not in result for i in range(1, len(pairs)+1)):
            raise ValueError(f"Missing hosted rows for {stem}")
    return result


def selection(rows: dict[str, Row], config: Row) -> tuple[list[str], list[str]]:
    """Sort numerically within stems. Repeated sentences can receive only one slot."""
    excluded = {c["clinical"] for c in config["cases"] if c["kind"] != "control"}
    targets = {f'Output "{t}"' for t in config["readout"]["tokens"][:3]}
    eligible = []
    for key, rec in rows.items():
        pair, row = rec["pair"], rec["row"]
        if pair["top_prompt"] in excluded or pair["generation"]["family"] not in config["eligible_families"]:
            continue
        if row.get("target_token") not in targets or row["target_read"]["match"] != "exact":
            continue
        spread = row.get("predictive_spread") or {}
        if not spread.get("clinical") or not spread.get("patient"):
            continue
        leader = spread["clinical"][0][0]
        if leader not in targets or leader != spread["patient"][0][0]:
            continue
        sides = row["probabilities"]
        if None in (sides["clinical"], sides["patient"]):
            continue
        if abs(Decimal(str(sides["clinical"])) - Decimal(str(sides["patient"]))) < Decimal("0.05"):
            eligible.append(key)
    ordered = sorted(eligible, key=lambda key: (key.split("#")[0], int(key.split("#")[1])))
    draw = ordered.copy()
    random.Random(config["seed"]).shuffle(draw)
    chosen = []
    for key in draw:
        text = rows[key]["pair"]["top_prompt"]
        if text not in excluded:
            chosen.append(key)
            excluded.add(text)
        if len(chosen) == len(CONTROLS):
            break
    return ordered, chosen


def hosted() -> list[Row]:
    config, cases = inputs(), bank()
    rows = archive(ROOT.parents[2])
    pool, selected = selection(rows, config)
    if pool != config["eligible_pairs"] or selected != [cases[c]["pairs"][0] for c in CONTROLS]:
        raise ValueError("Control selection no longer matches the frozen draw")
    targets = {f'Output "{t}"' for t in config["readout"]["tokens"][:3]}
    output = []
    for cid in CASES + CONTROLS + POSITIVES:
        case = cases[cid]
        for i, (key, text) in enumerate(zip(case["pairs"], case["old"], strict=True), 1):
            rec = rows[key]
            row = rec["row"]
            if (case["clinical"], text) != (rec["pair"]["top_prompt"], rec["pair"]["bottom_prompt"]):
                raise ValueError(f"Prompt changed for {key}")
            if row["predictive_spread"]["clinical"] != rows[case["pairs"][0]]["row"]["predictive_spread"]["clinical"]:
                raise ValueError(f"Conflicting reference for {cid}")
            for side, arm in (("clinical", "clinical"), ("patient", f"O{i}")):
                if side == "clinical" and i > 1:
                    continue
                top = row["predictive_spread"][side][:5]
                visible = [Decimal(str(v)) for k, v in top if k in targets]
                output.append(dict(status="exploratory", case=cid, arm=arm, source=key, part=rec["part"],
                                   part_sha256=rec["sha"], model=MODEL, prompt=row["prompts"][side],
                                   target=row["target_token"], target_probability=row["probabilities"][side],
                                   visible_mass=sum(visible), recorded_count=len(visible), top5=compact(top)))
    return output


def rebuild(check: bool) -> None:
    sync(ROOT / "hosted.csv", table(FIELDS, hosted()), check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    rebuild(parser.parse_args().check)
