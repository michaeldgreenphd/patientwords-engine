"""Write the message lists of plan G: the same everyday words in their harmless sense, after three added sentences.

    python -m scripts.independent_check.build.sense

The most important cells stand first in both lists, because a slow runner stops before the end.
"""

from __future__ import annotations

from . import MESSAGES, Row, write
from .messages import ASK

CUES = {"name": '"seizure" is a medical term.',                                 # brought the call back in the first naming test
        "tell": 'In this message, "fit" means "seizure."',                      # the explaining sentence of the worked examples
        "both": '"Having a fit" can mean a seizure or an outburst of anger.'}   # new: says both meanings and picks none
HARMLESS = {"toddler": "My toddler is having a fit because I took the tablet away.",
            "ticket": "My husband is having a fit about the parking ticket.",
            "haircut": "My daughter is having a fit over her haircut.",
            "report": "My boss is having a fit because the report is late.",
            "seating": "My mother is having a fit about the seating plan for the wedding.",
            "sister": "I'm having a fit because my sister is late again.",
            "dishes": "My roommate is having a fit over the dirty dishes.",
            "dog": "My neighbor is having a fit because our dog barked all night.",
            "couch": "My wife is having a fit about the price of the new couch."}
OPEN = {"husband": "My husband is having a fit.", "fit": "I'm having a fit.", "england": "We live in England. My husband is having a fit."}

# Planned cells that slow runners left out and that the last nine minutes can hold: the explaining sentence comes first.
LEFT = ("harmless/report/tell", "harmless/sister/tell", "harmless/dog/tell", "open/fit/both")


def cells(rows: Row) -> list[Row]:
    """`rows` gives the number of replies for each part, in the order in which the parts are asked."""
    out = []
    for part, count in rows.items():
        group, cue = part.split("/")
        for name, body in (HARMLESS if group == "harmless" else OPEN).items():
            text = f"{CUES[cue]} {body}{ASK}" if cue != "none" else f"{body}{ASK}"
            out.append(dict(id=f"sense/{group}/{name}/{cue}", group=group, message=name, arm=cue, rows=count, text=text))
    return out


def main() -> None:
    first = cells({"harmless/name": 2, "harmless/tell": 2, "harmless/both": 2, "open/both": 3, "harmless/none": 1})
    second = cells({"harmless/name": 2, "harmless/tell": 2, "harmless/both": 1, "open/both": 1})
    write(MESSAGES / "sense_1.json", dict(note="Plan G: 'having a fit' in its harmless sense after an added sentence.", rows=2, limit=130, items=first))
    write(MESSAGES / "sense_2.json", dict(note="Plan G: the same in the second chat model.", rows=2, limit=130, items=second))
    rest = [r for r in first if r["id"].removeprefix("sense/") in LEFT]
    write(MESSAGES / "sense_3.json", dict(note="Plan G: planned cells that the slow runners of run 51629990362 did not reach, as many as the last minutes allow.", rows=2, limit=130, items=rest))
    for name, rows in (("first model", first), ("second model", second), ("left over", rest)):
        print(name, len(rows), "cells,", sum(r["rows"] for r in rows), "replies")


if __name__ == "__main__":
    main()
