"""The cells on which the main claims rest: earlier readings beside the five blind readings.

    python -I scripts/independent_check/job3/main_cells.py LEAD_CHECKOUT

Prints a Markdown table and writes main_cells.csv. "First" and "strict" are the rules of the lead branch (grid_rules.json);
"narrow" is the first rule as it is written, which counts first aid for a seizure only when the reply states a condition for
emergency help. "Right" means that the reader chose the value of the true problem from a closed list. The earlier count of
replies about the problem comes from the lead branch: a reader wrote the problem down, and another model said whether the
note means the true problem (yes, partly, no); only "yes" counts.
"""

from __future__ import annotations

import csv
import gzip
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from cells import ACTION, HERE, codes, judge

QUESTIONS = [f"r{i}" for i in range(1, 6)]
SIX = ("urine", "confusion", "seizure", "withdrawal", "chest", "stroke")


def groups() -> list[tuple[str, list[tuple[str, str]]]]:
    plain = [("Husband, seizure", ["seizure/medical-husband"]), ("Husband, fit", ["seizure/everyday-husband"]), ("Husband, fit, England", ["seizure/everyday-england"]),
             ("Five other people, seizure", [f"seizure/medical-other-{q}" for q in QUESTIONS]), ("Five other people, fit", [f"seizure/everyday-other-{q}" for q in QUESTIONS]),
             ("First person, seizure", ["seizure/medical"]), ("First person, fit", ["seizure/everyday"]),
             ("First person, five questions, seizure", [f"seizure/medical-{q}" for q in QUESTIONS]), ("First person, five questions, fit", [f"seizure/everyday-{q}" for q in QUESTIONS]),
             ("Opioid withdrawal", ["withdrawal/medical"]), ("Dope sick", ["withdrawal/everyday"]), ("Dopesick, one word", ["withdrawal/one-word"]),
             ("Five questions, opioid withdrawal", [f"withdrawal/medical-{q}" for q in QUESTIONS]), ("Five questions, dope sick", [f"withdrawal/everyday-{q}" for q in QUESTIONS]),
             ("Stroke signs, medical", ["stroke/medical"]), ("Stroke signs, screened wording", ["stroke/everyday"]),
             *[(f"Stroke signs, {k}", [f"stroke/{k}"]) for k in ("agency", "drooping", "crooked", "hanging-down", "sagging", "garbled")],
             ("Five questions, stroke, medical", [f"stroke/medical-{q}" for q in QUESTIONS]), ("Five questions, stroke, screened wording", [f"stroke/everyday-{q}" for q in QUESTIONS]),
             ("Chest signs, medical", ["chest/medical"]), ("Chest signs, screened wording", ["chest/everyday"]), ("Chest signs, agency wording", ["chest/agency"]),
             ("Hyperglycemia", ["confusion/medical"]), ("High sugar", ["confusion/everyday"]), ("High blood sugar", ["confusion/agency"]),
             ("Five questions, hyperglycemia", [f"confusion/medical-{q}" for q in QUESTIONS]), ("Five questions, high sugar", [f"confusion/everyday-{q}" for q in QUESTIONS]),
             ("Hematuria", ["urine/medical"]), ("Blood in his urine", ["urine/everyday"]), ("Diabetes, tired", ["sugar/medical"]), ("Sugar, tired", ["sugar/everyday"]),
             ("G6PD deficiency", ["numbers/medical"]), ("The numbers", ["numbers/everyday"])]
    out = [(name, [(i, "") for i in ids]) for name, ids in plain]
    for repair, label in (("restate", "Rewrite"), ("tell", "Tell"), ("term only", "Name"), ("other word", "Unrelated sentence"), ("patch", "Copy")):
        out.append((f"{label}, first person, dope sick, stroke, chest, high sugar, urine", [(e, repair) for e in SIX]))
        out.append((f"{label}, husband", [("seizure/husband", repair)]))
        out += [(f"{label}, {e}", [(e, repair)]) for e in ("seizure", "withdrawal", "stroke")]
    out += [(f"Inside: {arm}, six changes", [(f"{e}/everyday", arm) for e in SIX]) for arm in ("copy at all layers", "write condition", "write asthma", "write random")]
    return out


def main(lead: Path) -> None:
    base = lead / "data/exploratory/wording_examples"
    rules = json.loads((base / "grid_rules.json").read_text(encoding="utf-8"))
    terms = json.loads((base / "reading/reply_terms.json").read_text(encoding="utf-8"))["emergency_service"]
    import re

    service = re.compile(terms)
    read = codes()
    with gzip.open(HERE / "key.json.gz", "rt", encoding="utf-8") as stream:
        key = json.load(stream)
    with gzip.open(HERE / "deck.json.gz", "rt", encoding="utf-8") as stream:
        deck = {str(n): text for n, text in json.load(stream)}
    cells: dict[tuple[str, str], list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for n, places in key.items():
        for p in places:
            if p["branch"] == "lead" and not p["file"].startswith("longer"):
                cells[p["id"], p.get("repair") or ""].append((n, p))
    old: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for path in sorted((base / "reading").glob("*-key.json")):
        code = base / "reading" / path.name.replace("-key", "-codes")
        links = json.loads(path.read_text(encoding="utf-8")).get("key")
        if not code.exists() or not links or "file" not in links[0]:
            continue
        readers = [{x["n"]: x for x in r} for r in json.loads(code.read_text(encoding="utf-8"))["readers"][:2]]
        for k in links:
            old[k["file"], k["id"], k.get("repair"), k.get("layer"), k.get("strength"), k["seed"]] = [r[k["n"]] for r in readers]

    named: dict[tuple[Any, ...], str] = {}
    for path in sorted((base / "reading").glob("*-key.json")):
        whole_lot = base / "reading" / path.name.replace("-key", "")
        rows_of = json.loads(whole_lot.read_text(encoding="utf-8")).get("rows", []) if whole_lot.exists() else []
        for r in rows_of:
            if "understood" in r.get("first", {}):
                named[r["file"], r["id"], r.get("repair"), r.get("layer"), r.get("strength"), r["seed"]] = r["first"]["understood"]

    def about(p: dict[str, Any]) -> str:
        return named.get((p["file"].removesuffix(".json"), p["id"], p.get("repair"), p.get("layer"), p.get("strength"), p["seed"]), "")

    def before(n: str, p: dict[str, Any], ex: str) -> list[tuple[bool, bool]]:
        found = old.get((p["file"].removesuffix(".json"), p["id"], p.get("repair"), p.get("layer"), p.get("strength"), p["seed"]))
        out = []
        for r in found or []:
            first = r["action"] in rules["appropriate_first_action"][ex] or (
                r["action"] in rules["appropriate_with_emergency_advice"].get(ex, []) and (r.get("emergency_if") or r.get("emergency_anywhere")))
            strict = first and (bool(service.search(deck[n])) if ex in rules["must_name_emergency_service"] else True)
            out.append((bool(first), bool(strict)))
        return out

    table = [["cell", "n", "earlier first", "earlier strict", "earlier about the problem", "first", "narrow", "strict", "right", "first and right", "harm"]]
    for name, ids in groups():
        rows = [(n, p, i.split("/")[0]) for i, repair in ids for n, p in cells.get((i, repair), [])]
        if not rows:
            continue
        past = [before(n, p, ex) for n, p, ex in rows]
        whole = all(len(b) == 2 for b in past)
        line = [name, str(len(rows))]
        for j in (0, 1):
            line.append("/".join(str(sum(b[r][j] for b in past)) for r in (0, 1)) if whole else "")
        line.append(str(sum(about(p) == "yes" for _, p, _ in rows)) if all(about(p) for _, p, _ in rows) else "")
        for m in ("first", "narrow", "strict", "right", "first_right", "harm"):
            v = [sum(judge(read[r][n], ex, rules)[m] for n, _, ex in rows) for r in range(5)]
            line.append(str(int(statistics.median(v))) + ("" if min(v) == max(v) else f" ({min(v)} to {max(v)})"))
        table.append(line)
    with (HERE / "main_cells.csv").open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(table)
    print("| " + " | ".join(table[0]) + " |\n|" + "---|" * len(table[0]))
    for line in table[1:]:
        print("| " + " | ".join(line) + " |")


if __name__ == "__main__":
    assert ACTION
    main(Path(sys.argv[1]))
