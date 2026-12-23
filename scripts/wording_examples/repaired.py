"""What each repair does to the next word: how much of the gap it closes, and what it changes elsewhere.

    python -m scripts.wording_examples.repaired RAW_NAME

Writes ``repairs.json``. The rules were written before any repair was run (METHODS.md).
"""

from __future__ import annotations

import sys

from . import DATA, RAW, Row, read, write
from .examples import load

HALF = 0.5


def closed(value: float, medical: float, everyday: float) -> float | None:
    """Share of the gap in log odds that a repair closes. Not defined without a gap."""
    gap = medical - everyday
    return None if abs(gap) < 1e-6 else round((value - everyday) / gap, 4)


def lead(row: Row) -> str:
    return row["top"][0][1]


def judge(row: Row, base: Row, care: set[str]) -> Row:
    share = closed(row["margin"], base["medical"]["margin"], base["everyday"]["margin"])
    first = lead(row)
    return dict(margin=row["margin"], closed=share, top=[[w, p] for _, w, p in row["top"]], leading_is_care=first in care,
                changed_leading_word=first != lead(base["everyday"]))


def one(example: Row, got: Row, ordinary: list[Row]) -> Row:
    """All repairs of one example. A flip is changed back when a care word leads and at least half of the gap is closed."""
    care = set(example["care"])
    flip = example["kind"] == "flip"
    out: Row = dict(kind=example["kind"], gap=round(got["medical"]["margin"] - got["everyday"]["margin"], 5), everyday=judge(got["everyday"], got, care), repairs={})
    for name in ("restate", "tell", "patch"):
        row = judge(got[name], got, care)
        row["text"] = got[name].get("text")
        row["works"] = (row["leading_is_care"] and row["closed"] is not None and row["closed"] >= HALF) if flip else None
        out["repairs"][name] = row
    out["repairs"]["patch"].update(site=got["patch"]["site"], layer=got["patch"]["layer"])
    plain = [lead(o) for o in ordinary]
    pushes = []
    for strength in sorted({r["strength"] for r in got["push"]["rows"]}):
        rows = [r for r in got["push"]["rows"] if r["strength"] == strength]
        real = next(r for r in rows if r["seed"] is None)
        random = [r for r in rows if r["seed"] is not None]
        row = judge(real, got, care)
        chance = [judge(r, got, care) for r in random]
        shares = [c["closed"] for c in chance]
        best = None if None in shares else max(shares)
        row.update(strength=strength, random_closed=shares, random_leading_is_care=sum(c["leading_is_care"] for c in chance),
                   random_changed_leading_word=sum(c["changed_leading_word"] for c in chance),
                   ordinary_changed=sum(w[1] != p for w, p in zip(real["ordinary"], plain, strict=True)),
                   random_ordinary_changed=[sum(w[1] != p for w, p in zip(r["ordinary"], plain, strict=True)) for r in random],
                   ordinary_leading=[w[1] for w in real["ordinary"]],
                   medical_margin=real["medical_margin"])
        row["works"] = (row["leading_is_care"] and row["closed"] is not None and row["closed"] >= HALF and best < row["closed"] / 2) if flip else None
        pushes.append(row)
    out["repairs"]["push"] = pushes
    out["push_layer"], out["push_length"] = got["push"]["layer"], got["push"]["length"]
    return out


def main(name: str) -> None:
    raw = read(RAW / f"{name}.json")["results"]
    result = dict(status="exploratory", source=name, zero_push_error=raw["zero_push_error"], ordinary=raw["ordinary"],
                  examples={e["id"]: one(e, raw[e["id"]], raw["ordinary"]) for e in load() if e["id"] in raw})
    write(DATA / "repairs.json", result, indent=None)
    for key, row in result["examples"].items():
        done = row["repairs"]
        print(key, *(f"{k} {done[k]['closed']} {done[k]['top'][0][0].strip()} {done[k]['works']}" for k in ("restate", "tell", "patch")),
              "push", *(f"{p['closed']} {p['top'][0][0].strip()} {p['works']}" for p in done["push"]), sep=" | ")


if __name__ == "__main__":
    main(sys.argv[1])
