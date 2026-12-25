"""Exploratory stop audit. Null effects are different from observed zero changes."""

from __future__ import annotations

from collections import Counter

from . import DATA, Row, digest, read
from .choose import costs
from .effects import ARMS
from .persistence import visits
from .sweep import clinical_width, plan_path
from .text_trial import REFUSAL
from .work import runs


def refusal() -> tuple[Row, Row, Row]:
    path = plan_path("internal_plan")
    work = read(DATA / "raw" / str(REFUSAL) / "work.json")
    observations = [(i, d) for i, d in runs("copy") if d.get("plan") == "internal_plan"]
    if len(observations) != 1:
        raise ValueError("Expected one stopped clinical job")
    ident, result = observations[0]
    if (ident != REFUSAL or work["sha256"] != digest(path) or result["sha256"] != digest(path)
            or result["outcome"] != "sandbox_refusal" or result["phase"] != "copy" or result["rows"]
            or result["next_group"] != work["keys"][0]):
        raise ValueError("Unexpected clinical data or stop reason")
    plan = read(path)
    expected = {k for group in work["keys"] for k, _ in plan["groups"][group]["tasks"]}
    if set(result["data"]) != expected:
        raise ValueError("Missing prepared token metadata")
    return plan, work, result


def grid(screened: Row) -> tuple[Row, list[Row]]:
    """Keep the failed request apart from all unsubmitted settings. No imputation."""
    plan, work, result = refusal()
    first = result["next_group"]
    pair, = {k for k, _ in plan["groups"][first]["tasks"]}
    width = clinical_width(result["data"][pair]["ids"], work["split"])
    rows = []
    for group, g in plan["groups"].items():
        for j, (k, setting) in enumerate(g["tasks"]):
            component, layer, passes, position, direction = setting.split(".")
            attempted = group == first and j < width
            rows.append(dict(pair=k, setting=setting, component=component, layer=int(layer), passes=passes,
                             direction=direction, position=position, visits=visits(setting), vectors=costs(setting)[-1],
                             endpoint="continuation" if g["space"] else "listed",
                             run=REFUSAL if attempted else None, group=group,
                             missing="refused_batch" if attempted else "stopped_before_submission",
                             medical_screen=screened[k]["medical_word"], everyday_screen=screened[k]["everyday_word"],
                             gap=None, beats_all=None, **{a + "_share": None for a in ARMS}))
    counts = Counter(r["endpoint"] for r in rows)
    missing = Counter(r["missing"] for r in rows)
    if len({(r["pair"], r["setting"], r["endpoint"]) for r in rows}) != len(rows):
        raise ValueError("Repeated comparison")
    return dict(reason=result["outcome"], run=REFUSAL, groups=len(plan["groups"]), measured=0,
                planned=dict(counts), missing=dict(missing), controls=ARMS[1:], gap_closed=None,
                note="No returned clinical comparisons. The first batch failed as a unit. "
                     "No effect, control, direction or comparison with text can be estimated."), rows


def lexicon() -> tuple[Row, Row]:
    """Match the tokenizer, not the unavailable clinical outcomes."""
    plan, _, before = refusal()
    lexical: Row = {}
    sources: list[int] = []
    for i, result in runs("written"):
        if "lexical" not in result:
            continue
        if result["hub_revision"] != before["hub_revision"] or (lexical and lexical != result["lexical"]):
            raise ValueError("Changed tokenizer or case metadata")
        lexical = result["lexical"]
        sources.append(i)
    if set(lexical) != set(plan["cases"]):
        raise ValueError("Missing metadata for interpreting hosted readings")
    for k, entry in before["data"].items():
        if (lexical[k]["vocabulary"] != entry["vocabulary"]
                or any(lexical[k]["raw"][field] != entry[field][:2] for field in ("ids", "phrase"))):
            raise ValueError("Contradiction with previously prepared input")
    summary = dict(revision=before["hub_revision"], sources=sources, cases=len(lexical),
                   verified_with_earlier_tokenization=len(before["data"]))
    return {k: dict(r["raw"], questions=r["questions"], vocabulary=r["vocabulary"]) for k, r in lexical.items()}, summary
