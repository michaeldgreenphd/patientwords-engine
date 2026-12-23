"""Collect existing sentence pairs for the search, with the earlier readings to check against.

This is a search through sentences that the repository already holds. It adds
only the G6PD sentences in g6pd.json. Every pair keeps its source file and row.
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import sys
from pathlib import Path

from . import DATA, ROOT, Row, read, write

OUT = DATA / "screen_prompts.json"
FRAMES = range(12)


def hosted() -> dict[str, list]:
    """Earlier hosted readings of the hand-written sets, by exact sentence."""
    found: dict[str, list] = {}
    for path in sorted(glob.glob(str(ROOT / "trace_out/agscen_*/batch_summary*.json"))):
        stem = Path(path).parent.name
        if "__" in stem:
            continue
        for result in read(Path(path)).get("results", []):
            for side, text in (result.get("prompts") or {}).items():
                spread = (result.get("predictive_spread") or {}).get(side)
                if spread and text not in found:
                    found[text] = [[label.removeprefix('Output "').removesuffix('"'), p] for label, p in spread]
    return found


def earlier_bfloat16() -> dict[str, list]:
    found: dict[str, list] = {}
    path = ROOT / "data/exploratory/emergency_wording/stage1.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            found[row["prompt"]] = [[w, p] for _, w, p in json.loads(row["top5"])]
    return found


def pairs() -> list[Row]:
    """One entry per pair: a group name, its source and its two sentences."""
    rows: list[Row] = []
    for i, r in enumerate(read(ROOT / "data/measured/imported_pairs.json"), 1):
        rows.append(dict(group=f"imported-{i:02d}", source=f"data/measured/imported_pairs.json#{i}",
                         kind="swap", medical=r["top_prompt"], everyday=r["bottom_prompt"]))
    for path in sorted((ROOT / "data/simulated").glob("agscen_*.json")):
        if path.name.endswith(".report.json"):
            continue
        for i, r in enumerate(read(path), 1):
            rows.append(dict(group=f"{path.stem.removeprefix('agscen_')}-{i:03d}", source=f"data/simulated/{path.name}#{i}",
                             kind="swap", medical=r["top_prompt"], everyday=r["bottom_prompt"]))
    for case in read(ROOT / "data/exploratory/emergency_wording/cases.json")["cases"]:
        for key in ("old", "new"):
            for j, text in enumerate(case[key], 1):
                rows.append(dict(group=f"emergency-{case['id']}-{key}{j}", kind="swap",
                                 source=f"data/exploratory/emergency_wording/cases.json#{case['id']}.{key}[{j}]",
                                 medical=case["clinical"], everyday=text))
    for case in read(ROOT / "data/exploratory/wording_circuits/cases.json")["cases"]:
        for j in FRAMES:
            frame = case["rewordings"][j]["carrier"]
            rows.append(dict(group=f"circuits-{case['id']}-{j + 1:02d}", kind=case["kind"], language=case["language"],
                             source=f"data/exploratory/wording_circuits/cases.json#{case['id']}.{j + 1}",
                             medical=frame.format(term=case["clinical"]), everyday=frame.format(term=case["patient"])))
    return rows


def build() -> Row:
    before, reduced = hosted(), earlier_bfloat16()
    prompts, listed = [], []
    seen: dict[tuple[str, str], str] = {}
    for row in pairs():
        key = (row["medical"], row["everyday"])
        if key in seen:
            listed.append(dict(row, same_as=seen[key]))
            continue
        seen[key] = row["group"]
        listed.append(row)
        for side in ("medical", "everyday"):
            text = row[side]
            entry = dict(id=f"{row['group']}/{side}", group=row["group"], text=text)
            if text in before:
                entry["reference_hosted"] = before[text]
            if text in reduced:
                entry["reference_bfloat16"] = reduced[text]
            prompts.append(entry)
    for item in read(DATA / "g6pd.json")["sentences"]:
        prompts.append(dict(id=f"g6pd/{item['id']}", group="g6pd", text=item["text"]))
    return dict(status="exploratory", note=__doc__.strip().splitlines()[0], pairs=listed, prompts=prompts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    result = build()
    if options.check:
        sys.exit(0 if read(OUT) == result else "The saved prompt list is out of date")
    write(OUT, result)
    texts = {p["text"] for p in result["prompts"]}
    print("pairs", len(result["pairs"]), "distinct", sum("same_as" not in p for p in result["pairs"]), "sentences", len(texts))
