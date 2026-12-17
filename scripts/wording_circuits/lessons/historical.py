"""Reconstruct exploratory comparisons using the original CSV columns."""

from __future__ import annotations

import json

from .. import emergency as old
from ..records import read_csv
from ..rules import groups, screen
from . import WITNESSES, load


def top(value: str) -> str:
    return "`" + value.strip().replace("|", "&#124;") + "`"


def ids(names: list[str]) -> str:
    return ", ".join(names) or "none"


def triad(changes: list[float]) -> str:
    """Count positive, zero, negative in that order, without rounding first."""
    return " / ".join(str(sum(test(v) for v in changes)) for test in (
        lambda x: x > 0, lambda x: x == 0, lambda x: x < 0))


def design() -> dict[str, str]:
    roster = load("roster")
    result = {"seed": roster[0]["seed"]}
    lengths, comparisons, independent = [], [], []
    for which in ("case", "control"):
        pool = [r for r in roster if r["role"] == which]
        for part in ("train", "test"):
            result[f"{part}_{which}"] = ids(sorted({r["case"] for r in pool if r["split"] == part}))
        for fname, model in (("stage1", "Gemma"), ("replication", "Qwen")):
            lookup = {(r["case"], r["arm"]): r for r in old.load(fname)}
            paired = [(lookup[r["case"], "clinical"], lookup[r["case"], r["arm"]]) for r in pool
                      if r["arm"] != "clinical"]
            changes = [int(b["length"]) - int(a["length"]) for a, b in paired]
            labels = [b for _, b in paired]
            by_id = groups(labels)
            longer = [float(r["drop"]) for r in labels]
            lengths.append(f"| {model} | {which} | {len(by_id)} | {len(paired)} | {triad(changes)} | "
                           f"{triad(longer)} | {sum(int(r['flip']) for r in labels)}/{len(labels)} |")
            if which == "case":
                hits = sum(sum(int(r["flip"]) for r in block) > len(block) / 2 for block in by_id.values())
                independent.append(f"{hits}/{len(by_id)}")
            if fname == "stage1":
                for cid, block in by_id.items():
                    ref = lookup[cid, "clinical"]
                    result[f"{cid}_lengths"] = f"{ref['length']} → " + ", ".join(r["length"] for r in block)
                if which == "case":
                    a, b = lookup["S2", "clinical"], lookup["S2", "N1"]
                    result.update(length=a["length"], other_length=b["length"],
                                  before=top(a["leader"]), after=top(b["leader"]),
                                  first=f"{float(a['mass']):.3f}", second=f"{float(b['mass']):.3f}")
    originals = old.load("stage1")
    result["old_count"] = str(sum(r["case"] in old.CASES and r["arm"].startswith("O") for r in originals))
    result["lengths"] = "\n".join(lengths)
    result["g_repeats"], result["q_repeats"] = independent
    first = groups(read_csv("stage1"))
    for cid in WITNESSES:
        block = first[cid]
        changes = [json.loads(r["lengths"])[1] - json.loads(r["lengths"])[0] for r in block]
        comparisons.append(f"| {cid} | {triad(changes)} | {screen(block).votes}/{len(block)} | "
                           f"{sum(int(r['flip']) for r in block)} | {sum(int(r['neutral_flip']) for r in block)} |")
    result["checks"] = "\n".join(comparisons)
    matches = [json.loads(r["matches"]) for r in read_csv("rerun_stage2") if r["case"] == "B2" and r["site"] == "base"]
    result["matched"] = str(len(matches[0]))
    result["versions"] = str(len({r["arm"] for r in roster if r["role"] == "case" and r["arm"] != "clinical"}))
    return result
