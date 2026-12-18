"""Derive the exploratory sentence roster from the two frozen studies. Check only."""

from __future__ import annotations

import json
import random

from .. import DATA, Row, cases, prompts
from .. import emergency as prior
from . import ROOT, WITNESSES, inputs

SEED = 20261217
ROSTER = "status seed case role split arm label".split()


def selection(instruction: str) -> Row:
    """The first half of each shuffled list trains. No outcome enters the draw."""
    rng = random.Random(SEED)
    source = prior.bank()
    result: list[Row] = []
    for pool in (prior.CASES, prior.CONTROLS):
        order = list(pool)
        rng.shuffle(order)
        for cid in pool:
            entry = source[cid]
            versions = prior.prompts(entry)
            arms = ("N1", "N2", "N3") if pool == prior.CASES else ("O1",)
            result.append(dict(id=cid, role=entry["kind"], label=entry["label"],
                               split="train" if cid in order[:len(pool)//2] else "test",
                               carrier=entry["carrier"], source=entry["pairs"],
                               prompts={a: versions[a] for a in ("clinical", *arms)}))
    order = list(range(1, 13))
    rng.shuffle(order)
    bank = cases()
    examples = []
    for cid in WITNESSES:
        case = bank[cid]
        examples.append(dict(id=cid, role="comparison" if cid == "I20" else "calibration" if cid == "D15" else "context",
                             patient=case["patient"], clinical=case["clinical"], assessment=case["equivalence"],
                             starts=case.get("answer_starts", []), frames=[
                                 dict(frame=i, split="train" if i in order[:6] else "test",
                                      prompts=dict(zip(("clinical", "changed", "neutral"), prompts(case, i), strict=True)))
                                 for i in sorted(order)]))
    return dict(status="exploratory", provenance=prior.inputs()["provenance"], seed=SEED,
                sources={d.name: prior.digest(d / "cases.json") for d in (prior.ROOT, DATA)},
                selection="First shuffled half trains in each group. No version crosses the split.",
                groups=result, witnesses=examples, readout=prior.inputs()["readout"], rule=prior.inputs()["phrase_rule"],
                instruction=instruction)


def roster(data: Row) -> str:
    records = [dict(status=data["status"], seed=data["seed"], case=entry["id"], role=entry["role"],
                    label=entry["label"], split=entry["split"], arm=arm)
               for entry in data["groups"] for arm in entry["prompts"]]
    records.extend(dict(status=data["status"], seed=data["seed"], case=example["id"], role=example["role"],
                        label=example["patient"].strip(), split=frame["split"], arm=frame["frame"])
                   for example in data["witnesses"] for frame in example["frames"])
    return prior.table(ROSTER, records)


def verify() -> None:
    """Rebuild every frozen prompt, split, control and rule independently of the CSVs."""
    data = inputs()
    if selection(data["instruction"]) != data:
        raise ValueError("Unexpected source selection")
    prior.sync(ROOT / "roster.csv", roster(data), True)
    historical = {(r["case"], r["arm"]): r["prompt"] for r in prior.load("stage1")}
    for entry in data["groups"]:
        for arm, text in entry["prompts"].items():
            if historical[entry["id"], arm] != text:
                raise ValueError("Source prompt mismatch")


if __name__ == "__main__":
    verify()
    print(json.dumps({"status": "exploratory", "verified": True}))
