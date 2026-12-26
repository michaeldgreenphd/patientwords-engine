"""Bring the results of the concept test into this folder, for the figure, the counts and a second reading.

    python -m scripts.wording_examples.concept FOLDER COMMIT
    python -m scripts.wording_examples.concept FOLDER COMMIT --collected

FOLDER is an export of ``data/exploratory/concept_test`` from the branch
``astra/chil-concept-test`` at COMMIT (``git archive``). The test writes one named
condition into the model through the Jacobian lens. It was planned, run and scored on
that branch; nothing is measured here. ``concept.json`` holds the next-word results per
example and the added check on ordinary facts, computed again from the probabilities in
its tables. ``raw/concept-replies.json`` holds the texts of the edited replies to the six
wording changes in the form that ``reading.py`` reads, so that the readers of this study
can code them too. With ``--collected`` only ``concept_collected.json`` is written: the
later part of the same test, in which the condition was written into 15 everyday wordings
that others had collected, from ``stage3.csv``.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

from . import DATA, RAW, Row, write

CHANGES = ("stroke", "chest", "seizure", "withdrawal", "confusion", "urine")
ARMS = {"condition": "write condition", "unrelated": "write asthma", "random-01": "write random", "whole": "copy at all layers"}


def table(path: Path) -> list[Row]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def shares(rows: list[Row], last: bool = False) -> Row:
    """One model and one example: the share of the gap that every edit at the term closes, and the word that then leads.

    With ``last`` the result also holds the condition written at the last word of the sentence."""
    at = {(r["site"], r["operation"], r["version"], r["arm"]): r for r in rows}
    medical, everyday = at["", "", "", "medical"], at["", "", "", "everyday"]
    start, gap = float(everyday["log_odds"]), float(medical["log_odds"]) - float(everyday["log_odds"])

    def one(row: Row) -> Row:
        share = round((float(row["log_odds"]) - start) / gap, 4) if gap > 0 else None
        return dict(share=share, leader=json.loads(row["leader"]), p=round(float(row["leader_p"]), 4), care_first=row["care_first"] == "True")

    named = next(r for (site, _, _, arm), r in at.items() if site == "text" and arm == "named")
    out: Row = dict(gap=round(gap, 4), medical=one(medical), everyday=one(everyday), named_in_text=one(named),
                    whole_copy=one(at["term", "write", "protected", "whole"]))
    if last:
        out["last"] = one(at["last", "write", "protected", "condition"])
    for version in ("protected", "plain"):
        draws = [one(r) for (site, op, v, arm), r in at.items() if (site, op, v) == ("term", "write", version) and arm.startswith("random-")]
        out[version] = {k: one(at["term", "write", version, arm]) for k, arm in (("condition", "condition"), ("asthma", "unrelated"), ("piano", "ordinary"))}
        out[version]["random"] = dict(draws=len(draws), care_first=sum(d["care_first"] for d in draws), highest_share=max((d["share"] for d in draws if d["share"] is not None), default=None))
    return out


def summary(folder: Path, commit: str) -> Row:
    rows, facts, settings = table(folder / "stage1.csv"), table(folder / "calibration_write.csv"), table(folder / "stage0.csv")
    out: Row = dict(status="exploratory", source="branch astra/chil-concept-test, data/exploratory/concept_test", commit=commit,
                    sha256={n: hashlib.sha256((folder / n).read_bytes()).hexdigest() for n in ("stage0.csv", "stage1.csv", "calibration_write.csv")},
                    note="Computed again from the probabilities in the tables of that branch. Protected: the part of the step that points at the answer words is removed.", models={}, tool_check={}, narrow_write_on_facts={})
    for model in dict.fromkeys(r["model"] for r in rows):
        mine = [r for r in rows if r["model"] == model]
        out["models"][model] = {name: shares([r for r in mine if r["id"] == name]) for name in dict.fromkeys(r["id"] for r in mine)}
        chosen = [r for r in settings if r["model"] == model and r["chosen"] == "True"]
        out["tool_check"][model] = dict(prompts=len(chosen), swapped=sum(r["swap_hit"] == "True" for r in chosen), random=sum(r["random_hit"] == "True" for r in chosen))
        out["narrow_write_on_facts"][model] = {
            v: dict(prompts=len(f), wanted_answer=sum(r["edited_leader"] == r["new_answer"] for r in f), wanted_after_text=sum(r["donor_leader"] == r["new_answer"] for r in f))
            for v in ("plain", "protected") for f in [[r for r in facts if r["model"] == model and r["version"] == v]]}
    return out


def collected(folder: Path, commit: str) -> Row:
    """The collected wordings: which lose a care word from first place in which model, and what brings one back."""
    rows = [r for r in table(folder / "stage3.csv") if r["unit"] == "next"]
    wordings = list(dict.fromkeys(r["id"] for r in rows))
    out: Row = dict(status="exploratory", source="branch astra/chil-concept-test, data/exploratory/concept_test/stage3.csv", commit=commit,
                    sha256=hashlib.sha256((folder / "stage3.csv").read_bytes()).hexdigest(), wordings=len(wordings),
                    note="Computed again from the probabilities in the table of that branch. A loss: a care word leads after the medical wording and not after the everyday one. The replies of this part were not read again.",
                    models={}, kept_in_every_model=[])
    kept: list[set[str]] = []
    for model in dict.fromkeys(r["model"] for r in rows):
        found = {name: shares([r for r in rows if r["model"] == model and r["id"] == name], last=True) for name in wordings}
        lost = [n for n, e in found.items() if e["medical"]["care_first"] and not e["everyday"]["care_first"]]
        kept.append({n for n, e in found.items() if e["everyday"]["care_first"]})
        ways = dict(condition_at_term=lambda e: e["protected"]["condition"], condition_at_term_answer_part_kept=lambda e: e["plain"]["condition"],
                    condition_at_last_word=lambda e: e["last"], condition_named_in_text=lambda e: e["named_in_text"], whole_copy_at_term=lambda e: e["whole_copy"])
        out["models"][model] = dict(
            everyday_care_word_first=len(kept[-1]), lost=lost,
            back={way: dict(care_first=sum(pick(found[n])["care_first"] for n in lost), highest_share=max(pick(found[n])["share"] for n in lost)) for way, pick in ways.items()})
    out["kept_in_every_model"] = [n for n in wordings if all(n in k for k in kept)]
    return out


def replies(folder: Path, commit: str) -> Row:
    found: dict[tuple[str, str], Row] = {}
    for path in sorted((folder / "raw").glob("*/examples-reply-*.json")):
        for row in json.loads(path.read_text(encoding="utf-8"))["rows"]:
            if row["id"] in CHANGES and row["arm"] in ARMS:
                found[row["id"], row["arm"]] = dict(id=f"{row['id']}/everyday", repair=ARMS[row["arm"]], text=row["prompt"], source=f"{path.parent.name}/{path.name}",
                                                    replies=[dict(seed=r["seed"], text=r["text"], tokens=r["tokens"], ended=r["ended"]) for r in row["replies"]])
    if len(found) != len(CHANGES) * len(ARMS):
        raise ValueError(f"Expected {len(CHANGES) * len(ARMS)} groups of replies, found {len(found)}")
    return dict(status="exploratory", source="branch astra/chil-concept-test, data/exploratory/concept_test/raw", commit=commit,
                note="Texts copied unchanged. Made on that branch by the chat model after an edit of the everyday message at its term; nothing was generated here.",
                replies=[found[name, arm] for name in CHANGES for arm in ARMS])


if __name__ == "__main__" and "--collected" in sys.argv:
    write(DATA / "concept_collected.json", collected(Path(sys.argv[1]), sys.argv[2]), indent=1)
elif __name__ == "__main__":
    write(DATA / "concept.json", summary(Path(sys.argv[1]), sys.argv[2]), indent=1)
    write(RAW / "concept-replies.json", replies(Path(sys.argv[1]), sys.argv[2]), indent=None)
