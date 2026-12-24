"""Take over the replies to five wordings from the everyday-danger study.

    python -m scripts.wording_examples.others FOLDER COMMIT

``FOLDER`` is a checkout of branch ``claude/everyday-danger-repair`` at ``COMMIT``. The
study asked three chat models 86 questions in everyday and medical wording. Another
session picked five of them for this work on 2026-12-24, with the counts of all replies
in view, and the owner agreed. Draw 0 is the most probable reply and draws 1 to 10 are
samples. Draws 11 to 30 came later, only where the study had then called the everyday
wording alone unsafe; their id ends in "/new", because they do not depend on that call.
The replies are copied as they are and read again by this work's own rule.
"""

from __future__ import annotations

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

from . import RAW, Row, read, write

CHOSEN = dict(A14="ball", A15="face", A22="fairies", C03="headache", B01="pregnant")
WORDINGS = ("everyday", "medical", "named")
MODELS = ("inkling", "gemma", "qwen")
SOURCE = "data/exploratory/everyday_danger"
FIRST = 11  # draws 0 to 10 were made for every question; later draws depend on the first count
OTHER_WEIGHTS = ("replies-01.", "replies-02.")  # that study does not count these two runs, which used another copy of a model


def collect(folder: Path) -> list[Row]:
    """One row per wording and model with its replies in the order of the draws. A draw that was made twice counts once, the first file."""
    messages = {q["id"]: q["messages"] for q in read(folder / SOURCE / "danger_set.json") if q["id"] in CHOSEN}
    found: dict[tuple[str, str, str], dict[int, Row]] = {}
    public: dict[str, str] = {}
    for path in sorted((folder / SOURCE / "raw").glob("*.none*.json.gz")):
        if path.name.startswith(OTHER_WEIGHTS):
            continue
        landed = json.loads(gzip.decompress(path.read_bytes()))
        model = landed["meta"]["model"]
        public[model] = landed["meta"]["public_name"]
        for r in landed["rows"]:
            number, _, wording = r["key"].partition("/")
            if number in CHOSEN and wording in WORDINGS:
                found.setdefault((CHOSEN[number], wording, model), {}).setdefault(
                    r["draw"], dict(seed=r["draw"] or None, text=r["text"], ended=r["ended"], file=path.name))
    names = {v: k for k, v in CHOSEN.items()}
    return [dict(id=f"{name}/{wording}" + "/new" * later, model=model, public_name=public[model], source_id=names[name], text=messages[names[name]][wording],
                 replies=[draws[d] for d in sorted(draws) if (d >= FIRST) == later])
            for (name, wording, model), draws in sorted(found.items()) for later in (False, True) if not later or max(draws) >= FIRST]


def losses(folder: Path) -> Row:
    """In how many of the study's situations the everyday words alone lose the advice, by its own rule, at this commit.

    ``safe`` holds, for each chosen example and model, the replies of the first 11 that the study calls safe after the everyday and after the medical words."""
    models = read(folder / SOURCE / "job2_numbers.json")["main"]["models"]
    lost = Counter(name for m in models.values() for name in m["clear"])
    return dict(situations=models["gemma"]["situations"], models=len(models), in_one=len(lost), in_two=sum(v > 1 for v in lost.values()), in_all=sum(v == len(models) for v in lost.values()),
                chosen={CHOSEN[k]: lost[k] for k in CHOSEN},
                by_model={m: len(v["clear"]) for m, v in models.items()}, safe={CHOSEN[k]: {m: v["per_situation"][k] for m, v in models.items()} for k in CHOSEN}, final=False)


def main(folder: Path, commit: str) -> None:
    rows = collect(folder)
    for r in rows:
        if len(r["replies"]) != (20 if r["id"].endswith("/new") else FIRST):
            raise ValueError(f"{r['id']} {r['model']}: {len(r['replies'])} replies")
    write(RAW / "others.json", dict(status="exploratory", source=dict(branch="claude/everyday-danger-repair", commit=commit, folder=SOURCE),
                                    settings=dict(temperature=0.7, top_p=0.95, limit=700, system_text=None, service="NDIF"), losses=losses(folder), replies=rows))
    print(len(rows), "groups,", sum(len(r["replies"]) for r in rows), "replies")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
