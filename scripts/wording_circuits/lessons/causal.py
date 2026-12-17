"""Exploratory contrasts that distinguish a generic insertion from a barrier and a copied state."""

from __future__ import annotations

import json
from statistics import median

from .. import Row
from ..records import read_csv
from ..rules import groups
from ..transfer import layer_counts
from . import historical


def interval(values: list[int]) -> str:
    ordered = sorted(set(values))
    pieces: list[tuple[int, int]] = []
    for value in ordered:
        if pieces and pieces[-1][1] == value - 1:
            pieces[-1] = (pieces[-1][0], value)
        else:
            pieces.append((value, value))
    return ", ".join(str(a) if a == b else f"{a}–{b}" for a, b in pieces) or "none"


def typical(rows: list[Row], field: str) -> str:
    values = [float(r[field]) for r in rows if r[field] not in (None, "")]
    return f"{median(values):.3f}" if values else "undefined"


def barriers() -> dict[str, str]:
    rerun = groups(read_csv("rerun_stage2"))
    result = historical.pragmatics()
    windows, shares = [], []
    for cid in ("B2", "B1"):
        data = groups(rerun[cid], "site")
        full = data["base"]
        usable = [r for r in full if abs(float(r["gap"])) >= 0.05]
        hit = sum(float(r["barrier_share"]) >= 0.5 for r in usable)
        unfiltered = sum(float(r["barrier_share"]) >= 0.5 for r in full)
        original = sum(float(r["original_share"]) >= 0.5 for r in full)
        shares.append(f"| {cid} | {historical.triad([float(r['gap']) for r in full])} | "
                      f"{typical(full, 'barrier_share')} | {unfiltered}/{len(full)} | "
                      f"{original}/{len(full)} | {hit}/{len(usable)} |")
        for k in ("ref_mass", "changed_mass", "filler_median", "gap", "barrier_share"):
            result[f"{cid}_{k}"] = f"{float(full[0][k]):.3f}"
        result[f"{cid}_frame"] = full[0]["frame"]
        result[f"{cid}_matched"] = str(len(json.loads(full[0]["matches"])))
        result[f"{cid}_fillers"] = str(len(json.loads(full[0]["fillers"])))
        result[f"{cid}_reversals"] = historical.ids([r["frame"] for r in full if float(r["gap"]) < 0])
        masked = data["attention"]
        result[f"{cid}_blocked"] = str(len(masked))
        result[f"{cid}_max"] = f"{max(max(float(r[k]) for k in ('mask_max','filler_mask_max')) for r in masked):g}"
        for window, pairs in groups(masked, "layer").items():
            valid = [r for r in pairs if r["difference"]]
            positive = sum(float(r["difference"]) > 0 for r in valid)
            if window == "0-25":
                result[f"{cid}_positive"] = f"{positive}/{len(valid)}"
                result[f"{cid}_filler"] = typical(valid, "filler_removed")
            windows.append(f"| {cid} | {window.replace('-', '–')} | {len(valid)}/{len(pairs)} | "
                           f"{typical(valid, 'removed')} | {typical(valid, 'filler_removed')} | "
                           f"{typical(valid, 'difference')} | {positive}/{len(valid)} |")
        final = layer_counts(data["final"])
        result[f"{cid}_tested"] = interval([x["layer"] for x in final if x["n"] == len(full)])
        result[f"{cid}_tested_n"] = str(sum(x["n"] == len(full) for x in final))
        result[f"{cid}_held"] = str(sum(x["holds"] for x in final))
        missing = set(range(max(x["layer"] for x in final) + 1)) - {x["layer"] for x in final}
        result[f"{cid}_absent"] = interval(list(missing))
        for x in final:
            if x["n"] < len(full):
                result[f"{cid}_partial"] = f"{x['layer']}"
                result[f"{cid}_partial_n"] = f"{x['n']}/{len(full)}"
    return dict(result, windows="\n".join(windows), shares="\n".join(shares))
