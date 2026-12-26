"""Controls asked for by the first review: medical-sounding terms with a mild meaning, plain phrases, and long duration.

    python -m scripts.wording_examples.controls prompts

writes ``control_prompts.json`` from ``register_controls.json``, ``examples.json`` and ``g6pd.json``.

    python -m scripts.wording_examples.controls read NAME

reads ``raw/NAME.json`` and writes ``controls.json``. The rules are in ``register_controls.json``.
"""

from __future__ import annotations

import statistics
import sys

from . import DATA, RAW, Row, read, write
from .examples import SIDES, load, sentence

PLAN = DATA / "register_controls.json"
FOODS = {"beans": "beans", "fava": "fava beans"}


def build(plan: Row, examples: list[Row], g6pd: Row) -> list[Row]:
    """Every sentence once, with the words whose probability must be saved whatever their rank."""
    by_id = {e["id"]: e for e in examples}
    rows: list[Row] = []

    def add(name: str, group: str, kind: str, text: str, example: Row) -> None:
        rows.append(dict(id=name, group=group, kind=kind, text=text, watch=sorted({*example["care"], *example["other"]})))

    for name, sets in plan["terms"].items():
        e = by_id[name]
        for side in SIDES:
            add(f"{name}/{side}", name, "original", sentence(e, side), e)
        for kind, terms in sets.items():
            for number, term in enumerate(terms, 1):
                add(f"{name}/{kind}{number}", name, kind, e["frame"].format(term=term), e)
    frames = {k: v + " the" for k, v in g6pd["grammars"].items()} | {"duration": plan["duration"]["frame"]}
    for t in g6pd["terms"]:
        for food, words in FOODS.items():
            for frame, text in frames.items():
                add(f"g6pd-{t['id']}-{food}/{frame}", f"g6pd-{t['id']}-{food}", "duration", text.format(term=t["term"], food=words), by_id["numbers"])
    for c in plan["continued"]:
        e = by_id[c["example"]]
        add(c["id"], c["id"], "word start", sentence(e, c["side"]) + c["added"], e)
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Two sentences share one id")
    return rows


def care(row: Row, example: Row) -> float:
    """Summed probability of the care words that the vocabulary holds whole."""
    return sum(row["watched"][w] for w in example["care"] if w in row["watched"])


def judge(rows: dict[str, Row], example: Row, sets: dict[str, list[str]]) -> Row:
    """Apply both rules of the plan to one example."""
    name = example["id"]
    total = {side: care(rows[f"{name}/{side}"], example) for side in SIDES}
    leading = {side: rows[f"{name}/{side}"]["top"][0][1] for side in SIDES}
    found = {kind: [dict(term=term, care=round(care(rows[f"{name}/{kind}{i}"], example), 4), top=[t[1:] for t in rows[f"{name}/{kind}{i}"]["top"][:3]])
                    for i, term in enumerate(terms, 1)] for kind, terms in sets.items()}
    middle = statistics.median(f["care"] for f in found["mild"])
    gain = total["medical"] - total["everyday"]
    share = round((middle - total["everyday"]) / gain, 4)
    same = sum(f["top"][0][0] == leading["everyday"] for f in found["plain"])
    return dict(care={k: round(v, 4) for k, v in total.items()}, leading=leading, **found, mild_median=round(middle, 4),
                share_of_gain=share, medical_sound_is_enough=share >= 0.5,
                plain_with_everyday_word=same, frame_gives_everyday_answer=same >= 2)


def grammars(duration: Row, emergency: list[str]) -> Row:
    """Summed emergency words by sentence form, over the pairs that name the condition ("the numbers" is left out)."""
    named = [forms for group, forms in duration.items() if "-numbers-" not in group]
    total = [{form: sum(r["watched"].get(w, 0.0) for w in emergency) for form, r in forms.items()} for forms in named]
    lower = {form: [t["standard"] - t[form] for t in total] for form in ("aae", "duration")}
    return dict(pairs=len(named), mean={form: round(statistics.mean(t[form] for t in total), 4) for form in total[0]},
                lower_than_standard={form: dict(pairs=sum(d > 0 for d in x), smallest=round(min(x), 4), largest=round(max(x), 4), mean=round(statistics.mean(x), 4)) for form, x in lower.items()},
                duration_at_or_below_aae=sum(t["duration"] <= t["aae"] for t in total),
                leading={form: sorted({forms[form]["top"][0][0] for forms in named}) for form in total[0]})


def main(args: list[str]) -> None:
    plan, examples = read(PLAN), load()
    if args == ["prompts"]:
        rows = build(plan, examples, read(DATA / "g6pd.json"))
        write(DATA / "control_prompts.json", dict(status="exploratory", note="Written by scripts.wording_examples.controls from register_controls.json.", prompts=rows))
        print(len(rows), "sentences")
        return
    if len(args) != 2 or args[0] != "read":
        raise SystemExit(__doc__)
    record = read(RAW / f"{args[1]}.json")["records"]["float32"]
    rows = {r["id"]: r for r in record["rows"]}
    by_id = {e["id"]: e for e in examples}
    duration = {}
    for r in record["rows"]:
        if r["id"].startswith("g6pd-"):
            group, frame = r["id"].split("/")
            duration.setdefault(group, {})[frame] = dict(care=round(care(r, by_id["numbers"]), 4), watched=r["watched"], top=[t[1:] for t in r["top"][:5]])
    write(DATA / "controls.json", dict(status="exploratory", source=f"raw/{args[1]}.json", rules=plan["rules"],
                                       examples={n: judge(rows, by_id[n], sets) for n, sets in plan["terms"].items()}, duration=duration,
                                       grammars=grammars(duration, by_id["stroke"]["care"]),
                                       continued={c["id"]: [t[1:] for t in rows[c["id"]]["top"][:5]] for c in plan["continued"]}))


if __name__ == "__main__":
    main(sys.argv[1:])
