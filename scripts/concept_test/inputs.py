"""Read only the fixed exploratory wording sets. Keep slots separate from literal data."""

from __future__ import annotations

from scripts.wording_circuits.emergency import inputs as bank
from scripts.wording_circuits.emergency.clauses import insert
from scripts.wording_examples.examples import SIDES, load

from . import DATA, Row, read


def examples() -> list[Row]:
    words = read(DATA / "words.json")
    out = []
    for group in ("wording_changes", "contrasts", "unknown"):
        for r in load(words[group]):
            sides = {s: dict(term=r[s], frame=r["frame"], question=r["question"]) for s in SIDES}
            out.append(dict(id=r["id"], family=r["id"], rule=r["id"], category=group,
                            sides=sides, care=r["care"], other=r["other"]))
    return out


def fallback() -> list[Row]:
    """All old and new versions in file order. Strip only the carrier for the reply question."""
    data = bank()
    spec = read(DATA / "words.json")["fallback"]
    ending = data["phrase_rule"]["ending"]
    output = []
    for source in data["cases"][:4]:
        name = source["id"]
        before = spec["prefixes"][name]

        def slot(text: str) -> Row:
            stem, tail = insert(text, source["carrier"]).split("{term}")
            if not stem.startswith(before) or not stem[len(before):]:
                raise ValueError(f"Bad term boundary in {text}")
            return dict(frame=before + "{term}" + tail, term=stem[len(before):],
                        question=before + "{term}. " + ending)

        medical = slot(source["clinical"])
        unrelated = dict(medical, term=spec["unrelated"][name])
        for key in ("old", "new"):
            for n, text in enumerate(source[key], 1):
                output.append(dict(id=f"{name}-{key}{n}", family=name, category="fallback",
                                   rule=spec["reply_rule"], care=spec["care"], other=spec["other"],
                                   sides=dict(medical=medical, everyday=slot(text), unrelated=unrelated)))
    if len(output) != 22:
        raise ValueError("Missing fallback rows")
    return output


def items(group: str) -> dict[str, Row]:
    if group == "examples":
        rows = examples()
    elif group == "wordings":
        from .sources import checked_rows

        rows = checked_rows()
    else:
        raise ValueError("Unknown input group")
    keyed = {r["id"]: r for r in rows}
    if not rows or len(rows) != len(keyed):
        raise ValueError("Empty group or duplicate IDs")
    for row in rows:
        for side in SIDES:
            entry = row["sides"][side]
            if any(entry[field].count("{term}") != 1 or "{" in entry[field].replace("{term}", "")
                   or "}" in entry[field].replace("{term}", "") for field in ("frame", "question")):
                raise ValueError(f"Missing or ambiguous term in {row['id']}")
            if not entry["term"].strip():
                raise ValueError(f"Empty term in {row['id']}")
    return keyed


def sentence(case: Row, side: str, field: str = "frame") -> str:
    entry = case["sides"][side]
    return entry[field].replace("{term}", entry["term"])


def medical_key(row: Row) -> str:
    """Only identical questions within one family can share a medical decode."""
    return row["family"] + "\n" + sentence(row, "medical", "question")
