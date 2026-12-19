"""Build the exploratory clause grid exclusively from the frozen questions and #213 insertions."""

from __future__ import annotations

from .. import Row
from ..bridge import replies
from ..emergency import CASES
from ..emergency import ROOT as PREVIOUS
from ..emergency import digest, load
from ..emergency.clauses import CONDITIONS
from ..lessons import inputs
from . import ROOT, checked

CLAUSE_RULE = "ef28a48daf414707854b8e5a82897a97cf8f3c64015fd0d0b284e61f2f49d3ae"
ITEMS = "95301ca8ee1c260843fa57a5d5e23bfbebd3ca002d1fe14f2013e1942e7b8d36"
ARMS = ("clinical", "N1", "N2", "N3")
CLAUSES = ("none", *CONDITIONS, *(f"{c}_filler" for c in CONDITIONS))


def rule() -> Row:
    return checked(ROOT / "barrier_rule.json", CLAUSE_RULE)


def build() -> Row:
    spec = rule()
    if digest(PREVIOUS / "stage3.csv") != spec["source_sha256"]:
        raise ValueError("Frozen clause source changed")
    earlier = {(r["case"], (r["matched"] + "_filler") if r["matched"] else r["variant"]): r
               for r in load("stage3") if r["arm"] == "clinical" and r["case"] in (*CASES, "P1")}
    ending = spec["question_ending"]
    names = {g["id"]: g["label"] for g in inputs()["groups"]}
    questions = replies.questions()
    items = []
    for c in CASES:
        for arm in ARMS:
            base = questions[c, arm]
            if not base.endswith(ending):
                raise ValueError("The question ending changed")
            root = base.removesuffix(ending)
            for condition in CLAUSES:
                source = spec["specific_belief"].get(c, c) if condition == "belief" else c
                old = earlier[source, condition]
                added = old["addition"]
                if condition != "none" and (not added or not added.startswith(" ")):
                    raise ValueError("Missing clause")
                count = int(old["token_count"])
                if condition in CONDITIONS and count != int(earlier[c, condition + "_filler"]["token_count"]):
                    raise ValueError("Different token count in the historical match")
                items.append(dict(case=c, name=names[c], arm=arm, split=replies.split(c), clause=condition,
                                  source=source, addition=added, start=len(root), expected=count,
                                  question=root + added + ending))
    if len({r["question"] for r in items}) != 224:
        raise ValueError("Expected 224 unique questions")
    return dict(status="exploratory", rule_sha256=CLAUSE_RULE, items=items)


def fixed() -> list[Row]:
    saved = checked(ROOT / "items.json", ITEMS)
    if saved != build():
        raise ValueError("Different planned items")
    return saved["items"]
