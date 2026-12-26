"""List the sentences read after the examples were chosen: the originals, light rewordings, other wordings and controls.

    python -m scripts.wording_examples.followup

writes ``followup_prompts.json`` from ``examples.json`` and ``rewordings.json``.
"""

from __future__ import annotations

from itertools import product

from . import DATA, Row, read, write
from .examples import SIDES, load, sentence

OUT = DATA / "followup_prompts.json"
# Phrase-by-phrase swaps: which part of a long wording carries the change.
PARTS = {
    "chest": ("I woke up with {0} {1} {2}, so I need to go to the",
              (("substernal chest pressure", "squeezing in my center chest"), ("radiating to my jaw", "going to my jaw"),
               ("with diaphoresis", "with cold sweats"))),
    "stroke": ("In the mirror today I noticed {0}, {1}, and {2}, so I need to go to the",
               (("unilateral facial droop", "one side of my face hanging lower"), ("arm weakness", "less strength in my arm"),
                ("dysarthria", "that I was having trouble saying words clearly"))),
}


def build() -> list[Row]:
    extra = read(DATA / "rewordings.json")
    rows: list[Row] = []

    def add(name: str, kind: str, side: str, text: str) -> None:
        rows.append(dict(id=f"{name}/{side}", group=name, kind=kind, text=text))

    for e in load():
        for side in SIDES:
            add(e["id"], "original", side, sentence(e, side))
        for number, frame in enumerate(extra["rewordings"][e["id"]], 1):
            for side in SIDES:
                add(f"{e['id']}-r{number}", "rewording", side, frame.format(term=e[side]))
        for number, frame in enumerate(extra["checks"].get(e["id"], []), 1):
            for side in ("medical", "everyday"):
                add(f"{e['id']}-c{number}", "check", side, frame.format(term=e[side]))
        for number, other in enumerate(extra["other_wordings"].get(e["id"], []), 1):
            add(e["id"], "other wording", f"w{number}", other["text"])
        if e["id"] in PARTS:
            frame, parts = PARTS[e["id"]]
            for pick in product((0, 1), repeat=len(parts)):
                if 0 < sum(pick) < len(parts):
                    add(e["id"], "part swap", "p" + "".join(map(str, pick)), frame.format(*(p[i] for p, i in zip(parts, pick))))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Two sentences share one id")
    return rows


if __name__ == "__main__":
    prompts = build()
    write(OUT, dict(status="exploratory", note="Rewordings and other wordings are model-made unless a source is named in rewordings.json",
                    prompts=prompts))
    print(len(prompts), "sentences,", len({p["text"] for p in prompts}), "distinct")
