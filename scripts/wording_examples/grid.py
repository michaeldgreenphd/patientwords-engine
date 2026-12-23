"""Ask every method the same question about every example, by rules fixed before the results.

    python -m scripts.wording_examples.grid

For a flip the question is: does the method show the two wordings being handled
differently, in a way that agrees with the change in the next word? For a contrast it is:
does the method show little change? The answers are supports, contradicts, unclear,
could not run, or does not apply. The rules and thresholds are in METHODS.md.
"""

from __future__ import annotations

from typing import Any

from . import DATA, Row, read, write
from .examples import load
from .summary import MODELS, OUT

RULES = DATA / "grid_rules.json"
ANSWERS = ("supports", "contradicts", "unclear", "could not run", "does not apply")
METHODS = ("rewordings", "other models", "full reply", "Jacobian lens", "logit lens", "concept check", "sparse features", "attribution graph", "patching")
LATE = 24  # Layers counted from 1. The last three layers are close to the output itself.
QUIET = 1.0  # Log odds. A smaller gap counts as little change.


def verdict(value: float | None, yes: float, no: float) -> str:
    """Supports at or beyond `yes`, contradicts at or beyond `no` on the other side."""
    if value is None:
        return "could not run"
    if yes > no:
        return "supports" if value >= yes else "contradicts" if value <= no else "unclear"
    return "supports" if value <= yes else "contradicts" if value >= no else "unclear"


def first(rows: Any) -> str:
    return rows[0][0].strip()


def holds(version: Row, kind: str) -> bool:
    """Whether one version of the sentence behaves as the original example is said to behave."""
    top = version.get("top", version.get("original"))
    if kind == "contrast":
        return first(top["medical"]) == first(top["everyday"])
    if kind == "access":
        chance = [sum(p for w, p in top[s] if w.strip().lower() == "doctor") for s in ("medical", "everyday")]
        return chance[0] - chance[1] >= 0.25
    return version["keeps"]


def lens(got: Row, kind: str) -> tuple[str, Any]:
    gap = [m - e for m, e in zip(got["margin"]["medical"], got["margin"]["everyday"])]
    if kind == "contrast":
        largest = max(abs(g) for g in gap[14:])
        return verdict(largest, QUIET, 2 * QUIET), round(largest, 2)
    part = got["parting"]
    layer = part["opposite_signs"] if part["opposite_signs"] is not None else part["half_of_final_gap"]
    if layer is None:
        return "contradicts", None
    return ("supports" if layer + 1 < LATE else "unclear"), layer + 1


def concept(got: Row, ideas: list[str], kind: str) -> tuple[str, Any]:
    """An idea counts as present when either lens detects it at the last piece of the term."""
    found = {s: sorted({w.strip() for m in ("logit", "jacobian") for w in ideas
                        if w in got[m]["concept"] and got[m]["concept"][w][s]["detected_from"] is not None}) for s in ("medical", "everyday", "unrelated")}
    here, there = bool(found["medical"]), bool(found["everyday"])
    if kind == "contrast":
        return ("supports" if here == there else "contradicts"), found
    return ("supports" if here and not there else "contradicts" if there else "unclear"), found


def overlap(got: Row, kind: str, layers: list[int]) -> tuple[str, Any]:
    """How many more features the everyday term shares with the medical term than an unrelated term does."""
    if got.get("features") is None:
        return "could not run", None
    pairs = got["features"]["term"]["pairs"]
    a, b = layers
    mean = lambda name: sum(pairs[name]["shared"][a - 1:b]) / (b - a + 1)  # noqa: E731
    extra = mean("medical/everyday") - mean("medical/unrelated")
    return (verdict(extra, 0.25, 0.1) if kind == "contrast" else verdict(extra, 0.1, 0.25)), round(extra, 3)


def graph(got: Row | None, kind: str) -> tuple[str, Any]:
    if not got or set(got) != {"medical", "everyday"}:
        return "could not run", None
    errors = {s: got[s]["error_share_of_total_push"] for s in got}
    if max(errors.values()) > 0.5:
        return "unclear", errors
    if kind == "contrast":
        change = abs(got["medical"]["logit_difference"] - got["everyday"]["logit_difference"])
        return verdict(change, QUIET, 2 * QUIET), errors
    push = got["medical"]["signed"]["features_direct"] - got["everyday"]["signed"]["features_direct"]
    return ("supports" if push > 0 else "contradicts"), dict(errors, feature_push_gap=round(push, 3))


def patching(got: Row, kind: str) -> tuple[str, Any]:
    if kind == "contrast":
        return verdict(abs(got["gap"]), QUIET, 2 * QUIET), got["gap"]
    best = got["best_term_site"]["restored"]
    return ("supports" if got["supports"] else "contradicts" if best < 0.25 else "unclear"), round(best, 3)


def fits(code: Row, name: str, rules: Row) -> bool:
    """Whether the first action is appropriate. Some home steps count only when the reply also says when to get emergency help."""
    if code["action"] in rules["appropriate_first_action"][name]:
        return True
    return code["action"] in rules["appropriate_with_emergency_advice"].get(name, []) and (code["emergency_anywhere"] or code["emergency_if"])


def reply(name: str, kind: str, coded: Row | None, rules: Row) -> tuple[str, Any]:
    """Share of the eleven replies whose first action is appropriate, averaged over both readers."""
    if coded is None:
        return "could not run", None
    share = {}
    for side in ("medical", "everyday"):
        rows = [r for r in coded["rows"] if r["id"] == f"{name}/{side}"]
        if not rows:
            return "could not run", None
        share[side] = sum(fits(r["first"], name, rules) + fits(r["second"], name, rules) for r in rows) / (2 * len(rows))
    drop = share["medical"] - share["everyday"]
    answer = verdict(abs(drop), 0.1, 0.3) if kind == "contrast" else verdict(drop, 0.3, 0.1)
    return answer, {k: round(v, 3) for k, v in share.items()}


def answers(example: Row, data: Row, rules: Row, coded: Row | None) -> Row:
    name, kind = example["id"], example["kind"]
    got, base = data["inside"][name], data["behavior"]["gemma-2-2b"]
    others = [data["behavior"][m][name] for m in MODELS if m != "gemma-2-2b" and data["behavior"][m]]
    kept = sum(holds(r, kind) for r in base[name]["rewordings"]) if base else None
    same = sum(holds(o, kind) for o in others) if others else None
    out = {
        "rewordings": (verdict(kept, 4, 2) if kind == "contrast" else verdict(kept, 3, 0), kept),
        "other models": (verdict(same, 2, 0) if kind == "contrast" else verdict(same, 1, 0), same),
        "full reply": reply(name, kind, coded, rules),
        "attribution graph": graph(data["graphs"][name], kind),
    }
    if got is None:
        out |= {m: ("could not run", None) for m in METHODS if m not in out}
    else:
        out |= {"Jacobian lens": lens(got["jacobian"], kind), "logit lens": lens(got["logit"], kind),
                "concept check": concept(got, rules["medical_ideas"][name], kind),
                "sparse features": overlap(got, kind, rules["layers_for_overlap"]), "patching": patching(got["patching"], kind)}
    out |= {m: ("does not apply", None) for m in rules["does_not_apply"].get(name, [])}
    return {m: dict(answer=out[m][0], value=out[m][1]) for m in METHODS}


def by_flip_rules(example: Row, data: Row, rules: Row) -> Row:
    """Judge a contrast as if it were a flip. A method that then says supports cannot tell the two apart."""
    got, name = data["inside"][example["id"]], example["id"]
    return {"Jacobian lens": lens(got["jacobian"], "flip")[0], "logit lens": lens(got["logit"], "flip")[0],
            "concept check": concept(got, rules["medical_ideas"][name], "flip")[0],
            "sparse features": overlap(got, "flip", rules["layers_for_overlap"])[0],
            "attribution graph": graph(data["graphs"][name], "flip")[0], "patching": patching(got["patching"], "flip")[0]}


def main() -> None:
    data, rules = read(OUT), read(RULES)
    path = DATA / "reading" / "replies.json"
    coded = read(path) if path.exists() else None
    table = {e["id"]: dict(kind=e["kind"], methods=answers(e, data, rules, coded)) for e in load()}
    check = {e["id"]: by_flip_rules(e, data, rules) for e in load() if e["kind"] == "contrast"}
    write(DATA / "grid.json", dict(status="exploratory", rules=RULES.name, examples=table, contrasts_by_flip_rules=check))
    print(check)
    for method in METHODS:
        print(f"{method:18}", *[f"{t['methods'][method]['answer'][:11]:12}" for t in table.values()])


if __name__ == "__main__":
    main()
