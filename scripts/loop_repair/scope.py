"""Trace contrasts back to the source. Keep the frozen all-pair design and a restricted match."""

from __future__ import annotations

from functools import lru_cache

from . import BANK, DATA, ROOT, Row, digest, encode, read
from .bank import unpack
from .collect import preserve
from .replies import EXTRA, SLATE, panel
from .screen import readings, score, selection

PATH = DATA / "scope.json"
RESTRICTED = EXTRA


def audit(bank: Row) -> Row:
    """Only published design metadata and prior meaning ratings enter this audit."""
    manifest: dict[str, str] = {}

    @lru_cache(maxsize=None)
    def source(name: str) -> list:
        path = ROOT / name
        manifest[name] = digest(path)
        return read(path)

    info: dict[str, Row] = {}
    terms = read(DATA / "sourced.json")["rows"]
    examples = read(BANK / "examples.json")
    dropped = {v["id"]: v for v in examples["dropped"]}
    for k, p in bank["pairs"].items():
        if not p["guide"]:
            continue
        reason = "addition" if p["status"] == "addition" else ""
        prior: list[str] = []
        basis = None
        for entry in terms:
            # The other endings for the same exact term inherit only a warning.
            if p["group"] != entry["example_id"]:
                continue
            a, b = [bank["prompts"][p[side]][slice(*span)].strip(" ,.!?") for side, span
                    in zip(("medical", "everyday"), p["spans"], strict=True)]
            if (a, b) in ((entry["medical_wording"], entry["phrase"]),
                          ("a " + entry["medical_wording"], "an " + entry["phrase"])):
                prior = entry["reader_codes"]
                basis = entry["item_id"]
        if p["group"] in dropped:
            evidence = dropped[p["group"]]
            if all(evidence[s] in bank["prompts"][p[s]] for s in ("medical", "everyday")):
                prior = [v["same_meaning"] for v in evidence["readers"]]
                basis = evidence["id"]
        info[k] = dict(source_controls=reason, prior=prior, prior_from=basis, provenance=[])
    circuits = read(ROOT / "data/exploratory/wording_circuits/cases.json")
    equivalence = {v["id"]: v["equivalence"] for v in circuits["cases"]}
    for row in bank["rows"]:
        k = row["pair"]
        if k not in info or row["panel"] != "ranked":
            continue
        path, index = row["source"].split("#")
        rec = dict(id=row["id"], path=row["source"])
        if path.startswith("data/simulated/"):
            original = source(path)[int(index)-1]
            p = bank["pairs"][k]
            if any(original[name] != bank["prompts"][p[side]] for name, side in
                   (("top_prompt", "medical"), ("bottom_prompt", "everyday"))):
                raise ValueError(f"Wrong source at {row['id']}")
            g = original["generation"]
            kind = g.get("pair_kind")
            rec.update(kind=kind, top_variant=g.get("top_variant"), bottom_variant=g.get("bottom_variant"),
                       family=g.get("family"), verdict=g.get("owner_verdict"),
                       changed_to_tier=(g.get("changed_fact") or {}).get("right_care_after"))
            if kind in {"changed_fact", "within_register_paraphrase", "added_explanation", "hedge_variant",
                        "syntax_only"}:
                info[k]["source_controls"] = kind
            elif g.get("family") == "minimizing_hedged":
                info[k]["source_controls"] = "hedge_variant"
        if "/wording_circuits/" in path:
            rec["equivalence"] = equivalence[index.split(".")[0]]
        info[k]["provenance"].append(rec)
    for r in info.values():
        r["prior_different"] = r["prior"] == ["different", "different"]
        r["register"] = not r["source_controls"]
        r["restricted"] = r["register"] and not r["prior_different"]
    return dict(status="exploratory", labels=info, sources=manifest)


def redo(bank: Row, report: Row) -> Row:
    """The same pairing procedure, excluding controls and known non-equivalent terms."""
    data, _ = readings()
    scores = score(bank, data)
    for k, p in scores.items():
        if p["guide"] and not report["labels"][k]["restricted"]:
            p["guide"] = None
    return selection(bank, scores)


if __name__ == "__main__":
    from collections import Counter

    b = unpack()
    reference = read(SLATE)
    report = audit(b)
    preserve(PATH, encode(report))
    secondary = redo(b, report)
    preserve(RESTRICTED, encode(secondary))
    print(Counter(row["source_controls"] for row in report["labels"].values()))
    print(sum(row["prior_different"] for row in report["labels"].values()), "earlier different readings")
    print("restricted", len(secondary["matches"]), len(secondary["supplement"]))
    print("additional pairs", len(set(secondary["pairs"])-set(reference["pairs"])))
    print("expanded", len(panel()["pairs"]), len(panel()["new"]), len(panel()["reuse"]))
