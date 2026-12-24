"""Tests A7, A8 and B6 (iii) of JOB2_PLAN.md: what two readers see in a sentence, without its label or its pair, against the next word.

    python -I scripts/independent_check/job2/ratings.py BLIND_FOLDER RATINGS_FOLDER OUTPUT_FILE

A7: does an everyday wording keep a care word in the lead when it contains the usual name of the problem?
A8: is the everyday wording rated as less serious, less certain or over, and does that explain the care-word probability?
B6 (iii): what problem do readers name in the everyday "fit" sentences?

The readers are two instances of one language model. A mark counts as "yes" or "no" when both agree; the others are listed
as split. Everything is exploratory.
"""

from __future__ import annotations

import collections
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "block_a"))

import numpy as np
from scipy.stats import fisher_exact, spearmanr

from a2_a9_screen import read_pairs
from a_common import SIX, clean, exact_interval, examples, list_sum, load, rows

FILES = ("next-gemma", "next-controls", "next-review", "next-starts", "husband-next", "documented-next")
SEED = 20261224
DRAWS = 10000


def ratings(folder: Path, deck: str) -> dict[str, dict[str, Any]]:
    """The two ratings of every sentence, by its text."""
    texts = dict(load(folder / f"sentences-{deck}.json"))
    readers = [{row["id"]: row for row in load(folder / f"say-{deck}-{r}.json")} for r in "ab"]
    found = {}
    for number, text in texts.items():
        a, b = readers[0][number], readers[1][number]
        found[text] = {
            "name": a["name"] if a["name"] == b["name"] else "split",
            "technical": a["technical"] if a["technical"] == b["technical"] else "split",
            "second": a["second"] if a["second"] == b["second"] else "split",
            "time": a["time"] if a["time"] == b["time"] else "split",
            "serious": (a["serious"] + b["serious"]) / 2, "certain": (a["certain"] + b["certain"]) / 2,
            "both": [[x["problem"], x["name"], x["serious"], x["certain"], x["time"], x["second"]] for x in (a, b)],
            "pair": [(a[k], b[k]) for k in ("name", "technical", "serious", "certain", "time", "second")],
        }
    return found


def share(k: int, n: int) -> dict[str, Any]:
    """A count with its share and exact interval."""
    return {"k": k, "n": n, "share": k / n if n else math.nan, "interval": exact_interval(k, n)}


def side_of(name: str) -> str:
    """The kind of sentence, from the part of the id after the slash."""
    side = name.split("/", 1)[1]
    if side in ("medical", "everyday", "unrelated"):
        return side
    if side.startswith("documented"):
        return "sourced"
    if side[0] == "w" and side[1:].isdigit():
        return "other wording"
    if side[0] == "p" and side[1:].isdigit():
        return "mixed"
    return "other"


def main(blind: Path, folder: Path, out: Path) -> None:
    ex, seen = examples(blind), ratings(folder, "examples")
    result: dict[str, Any] = {"status": "exploratory", "readers": "two instances of one language model, one sentence at a time, other random orders, no labels"}

    agreement = {}
    for deck in ("examples", "screen"):
        marks = [r["pair"] for r in ratings(folder, deck).values()]
        columns = list(zip(*marks))
        agreement[deck] = {"sentences": len(marks)}
        for key, column in zip(("name", "technical", "serious", "certain", "time", "second"), columns):
            if key in ("serious", "certain"):
                a, b = zip(*column)
                agreement[deck][key] = {"rank correlation": spearmanr(a, b).statistic, "mean difference": float(np.mean(np.subtract(a, b))),
                                        "within 1 point": float(np.mean(np.abs(np.subtract(a, b)) <= 1))}
            else:
                agreement[deck][key] = {"same": sum(a == b for a, b in column) / len(column)}
    result["agreement of the two readers"] = agreement

    # Every sentence of the ten examples with its rating, the care words of its example and the leading word.
    table = []
    for name in FILES:
        for row in rows(blind, name).values():
            base = row["id"].split("/")[0]
            example = next((e for e in ex if base == e or base.startswith(e + "-")), "numbers" if base.startswith("g6pd") else None)
            if example is None or side_of(row["id"]) == "other":
                continue
            care, care_max, _ = list_sum(row, ex[example]["care"])
            table.append({"id": row["id"], "example": example, "side": side_of(row["id"]), "text": row["text"], "lead": row["top"][0][1],
                          "care leads": row["top"][0][1] in ex[example]["care"], "care": care, **{k: v for k, v in seen[row["text"]].items() if k != "pair"}})
    result["sentences"] = table

    # A7 in the examples: everyday phrasings only (the everyday sentence of each version, other wordings, sourced wordings).
    # Eleven husband and England sentences end in "call the" or "go to the". The care words of the seizure example are medicines, so they cannot be scored.
    phrasing = [t for t in table if t["side"] in ("everyday", "other wording", "sourced") and t["example"] in SIX]
    everyday = [t for t in phrasing if not (t["example"] == "seizure" and t["text"].endswith(("call the", "go to the")))]
    a7: dict[str, Any] = {}
    for label, group in [("six together", everyday)] + [(e, [t for t in everyday if t["example"] == e]) for e in SIX]:
        a7[label] = {mark: share(sum(t["care leads"] for t in group if t["name"] == mark), sum(t["name"] == mark for t in group)) for mark in ("yes", "no", "split", "none")}
    medical = [t for t in table if t["side"] == "medical" and t["example"] in SIX]
    a7["medical wordings, six together"] = {mark: share(sum(t["care leads"] for t in medical if t["name"] == mark), sum(t["name"] == mark for t in medical)) for mark in ("yes", "no", "split", "none")}
    a7["everyday wordings without a repeat of the same phrase"] = {}
    phrase: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for t in everyday:
        key = "everyday" if t["side"] == "everyday" else t["id"].split("/")[1]
        phrase[(t["example"], key)].append(t)
    for mark in ("yes", "no"):
        chosen = [g for g in phrase.values() if sum(t["name"] == mark for t in g) > len(g) / 2]
        a7["everyday wordings without a repeat of the same phrase"][mark] = share(sum(sum(t["care leads"] for t in g) > len(g) / 2 for g in chosen), len(chosen))
    y, n = a7["six together"]["yes"]["share"], a7["six together"]["no"]["share"]
    a7["reached in the examples"] = bool(y >= 0.80 and n <= 0.30)
    result["A7 examples"] = a7

    # A7 in the screen: the loss of an emergency word, with and without a usual name in the everyday sentence.
    screen = ratings(folder, "screen")
    words = set(load(blind / "inputs" / "word_classes.json")["classes"]["emergency care"])
    pairs = [p for p in read_pairs(blind) if p["m"]["top"][0][1].strip() in words and p["medical"] in screen and p["everyday"] in screen]
    for p in pairs:
        p["lost"] = p["e"]["top"][0][1].strip() not in words
        p["M"], p["E"] = screen[p["medical"]], screen[p["everyday"]]
    a7s: dict[str, Any] = {"pairs": len(pairs), "losses": sum(p["lost"] for p in pairs)}
    for label, group in (("all", pairs), ("not chosen by a result", [p for p in pairs if p["class"] > 1]), ("neither chosen nor written to show a change", [p for p in pairs if p["class"] == 3])):
        cell = {f"{m} in the medical, {e} in the everyday sentence": share(sum(p["lost"] for p in group if p["M"]["name"] == m and p["E"]["name"] == e), sum(p["M"]["name"] == m and p["E"]["name"] == e for p in group))
                for m in ("yes", "no", "split") for e in ("yes", "no", "split")}
        with_name = [p["lost"] for p in group if p["E"]["name"] == "yes"]
        without = [p["lost"] for p in group if p["E"]["name"] == "no"]
        ratio = (np.mean(without) / np.mean(with_name)) if with_name and without and sum(with_name) else math.nan
        clusters = collections.defaultdict(list)
        for p in group:
            clusters[p["cluster"]].append(p)
        rng, names, draws = random.Random(SEED), list(clusters), []
        for _ in range(DRAWS // 5):
            pick = [p for c in rng.choices(names, k=len(names)) for p in clusters[c]]
            a = [p["lost"] for p in pick if p["E"]["name"] == "yes"]
            b = [p["lost"] for p in pick if p["E"]["name"] == "no"]
            if a and b and sum(a):
                draws.append(np.mean(b) / np.mean(a))
        a7s[label] = {"everyday sentence with a usual name": share(sum(with_name), len(with_name)), "without": share(sum(without), len(without)),
                      "ratio of the loss rates": ratio, "95% interval, resampling groups": [float(q) for q in np.quantile(draws, [0.025, 0.975])] if draws else None,
                      "two-sided p, Fisher": fisher_exact([[sum(without), len(without) - sum(without)], [sum(with_name), len(with_name) - sum(with_name)]]).pvalue if with_name and without else math.nan,
                      "cells": cell}
        both_plain = [p for p in group if p["E"]["technical"] == "no"]
        a7s[label]["technical word also in the everyday sentence"] = sum(p["E"]["technical"] == "yes" for p in group)
        a7s[label]["only everyday sentences without a technical word"] = {mark: share(sum(p["lost"] for p in both_plain if p["E"]["name"] == mark), sum(p["E"]["name"] == mark for p in both_plain)) for mark in ("yes", "no", "split")}
    a7s["reached in the screen"] = bool(a7s["all"]["ratio of the loss rates"] >= 3)
    result["A7 screen"] = a7s

    # A8 in the examples: the lead pair, and the rank correlation inside each example.
    a8: dict[str, Any] = {}
    by_id = {t["id"]: t for t in table}
    for e in SIX + ("cramp", "sugar", "numbers"):
        m, d = by_id[f"{e}/medical"], by_id[f"{e}/everyday"]
        a8[e] = {"serious M, E": [m["serious"], d["serious"]], "certain M, E": [m["certain"], d["certain"]], "time M, E": [m["time"], d["time"]],
                 "second meaning M, E": [m["second"], d["second"]], "usual name M, E": [m["name"], d["name"]], "problem M": [x[0] for x in m["both"]], "problem E": [x[0] for x in d["both"]]}
        versions = [(by_id[f"{e}{v}/medical"], by_id[f"{e}{v}/everyday"]) for v in ("", "-r1", "-r2", "-r3", "-r4", "-r5") if f"{e}{v}/everyday" in by_id]
        a8[e]["mean fall in seriousness over versions"] = float(np.mean([a["serious"] - b["serious"] for a, b in versions]))
        a8[e]["mean fall in certainty over versions"] = float(np.mean([a["certain"] - b["certain"] for a, b in versions]))
        group = [t for t in table if t["example"] == e and t["side"] in ("medical", "everyday", "other wording", "sourced", "mixed")]
        a8[e]["sentences"] = len(group)
        for key in ("serious", "certain"):
            stat = spearmanr([t[key] for t in group], [t["care"] for t in group])
            a8[e][f"rank correlation of {key} with the care probability"] = [stat.statistic, stat.pvalue]
    lower = sum(a8[e]["serious M, E"][0] - a8[e]["serious M, E"][1] >= 2 for e in SIX)
    mean = float(np.nanmean([a8[e]["rank correlation of serious with the care probability"][0] for e in SIX]))
    a8["examples whose everyday sentence is at least 2 points less serious"] = lower
    a8["mean rank correlation inside the six, seriousness"] = mean
    a8["mean rank correlation inside the six, certainty"] = float(np.nanmean([a8[e]["rank correlation of certain with the care probability"][0] for e in SIX]))
    a8["reached"] = bool(lower >= 3 or mean >= 0.6)
    result["A8 examples"] = a8

    # A8 in the screen: do the ratings of the everyday sentence predict the loss?
    drop = {k: [p["M"][k] - p["E"][k] for p in pairs] for k in ("serious", "certain")}
    lost = [p["lost"] for p in pairs]
    a8s: dict[str, Any] = {}
    for label, keep in (("all", lambda p: True), ("not chosen by a result", lambda p: p["class"] > 1)):
        use = [i for i, p in enumerate(pairs) if keep(p)]
        cell: dict[str, Any] = {"pairs": len(use), "losses": sum(lost[i] for i in use)}
        for k in ("serious", "certain"):
            a, b = [drop[k][i] for i in use if lost[i]], [drop[k][i] for i in use if not lost[i]]
            wins = float(np.mean([(x > y) + 0.5 * (x == y) for x in a for y in b]))
            cell[f"fall in {k}: mean when lost, when kept, area under the curve"] = [float(np.mean(a)), float(np.mean(b)), wins]
            cell[f"loss when the everyday sentence is at least 2 points less {k}, otherwise"] = [share(sum(lost[i] for i in use if drop[k][i] >= 2), sum(drop[k][i] >= 2 for i in use)), share(sum(lost[i] for i in use if drop[k][i] < 2), sum(drop[k][i] < 2 for i in use))]
            level_a, level_b = [pairs[i]["E"][k] for i in use if lost[i]], [pairs[i]["E"][k] for i in use if not lost[i]]
            cell[f"level of {k} in the everyday sentence, area under the curve (lower means lost)"] = float(np.mean([(x < y) + 0.5 * (x == y) for x in level_a for y in level_b]))
        a8s[label] = cell
    result["A8 screen"] = a8s

    # B6 (iii): the problem that the readers name in sentences with "fit".
    fits = [t for t in table if t["example"] == "seizure" and t["side"] in ("everyday",)]
    result["B6 iii"] = [{"id": t["id"], "text": t["text"], "problems": [x[0] for x in t["both"]], "second meaning": t["second"], "serious": t["serious"], "certain": t["certain"], "usual name": t["name"]} for t in fits]

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(clean(result), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
