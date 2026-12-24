"""Exploratory calibration, next-token tables and compact, unstyled figure data."""

from __future__ import annotations

import json
import math
from collections.abc import Iterator

from . import DATA, MODELS, Row, read
from .calibration import checked_lock
from .effects import comparisons, outcome
from .inputs import items

PRIMARY = "term/write/protected"
POINTS = ("condition", "unrelated", "ordinary", "max_random", "whole")


def token(word: str) -> str:
    """Preserve leading spaces, newlines and formula-like tokens in CSV."""
    return json.dumps(word, ensure_ascii=False)


def calibration() -> tuple[list[Row], Row]:
    """Tabulate all nine settings for every prompt. Recompute the lock from the raw job files."""
    lock = checked_lock()
    plan = read(DATA / "calibration.json")
    results = []
    for model in MODELS:
        result = lock["models"][model]
        rows = read(DATA / result["path"])["rows"]
        result["readout_checks"] = dict(
            original_first=sum(r["clean"]["word"] == p[3] for r, p in zip(rows, plan["prompts"])),
            already_desired=sum(r["clean"]["word"] == p[4] for r, p in zip(rows, plan["prompts"])),
            original_then_desired=sum(r["clean"]["word"] == p[3]
                                      and r["variants"][result["winner"]]["swap"]["word"] == p[4]
                                      for r, p in zip(rows, plan["prompts"])),
            source_in_top100=sum(r["source_answer_rank"] <= 100 for r in rows),
            max_final_error=max(r["final_max_error"] for r in rows),
            max_self_error=max(r["self_max_error"] for r in rows))
        for j, (prompt, row) in enumerate(zip(plan["prompts"], rows, strict=True)):
            text, old, new, original, wanted = prompt
            for k, (setting, variant) in enumerate(zip(result["scores"], row["variants"], strict=True)):
                trial = dict(status="exploratory", unit="calibration", model=model, prompt=text,
                             source=f"{result['path']}#/rows/{j}/variants/{k}", seed=plan["seed"],
                             original=token(old), replacement=token(new), expected=token(original),
                             desired=token(wanted), source_answer_rank=row["source_answer_rank"],
                             final_max_error=row["final_max_error"], self_max_error=row["self_max_error"],
                             first_block=setting["layers"][0], last_block=setting["layers"][-1],
                             strength=setting["strength"], chosen=k == result["winner"], passed=result["passed"])
                for arm, val in dict(clean=row["clean"], **variant).items():
                    trial[arm] = token(val["word"])
                    trial[arm + "_p"] = val["p"]
                    if arm != "clean":
                        trial[arm + "_hit"] = row["clean"]["word"] != wanted and val["word"] == wanted
                results.append(trial)
    return results, lock


def point_fields(point: Row) -> Row:
    return dict(leader_id=point["first"]["id"], leader=token(point["first"]["word"]),
                leader_p=point["first"]["p"], care_first=point["care_first"], care_p=point["care"],
                other_p=point["other"], log_odds=point["margin"])


def edit_rows(model: str, case: Row, record: Row) -> Iterator[Row]:
    """One row per prediction. Only write shares compare against the everyday baseline."""
    raw, effect, source = record["row"], record["effect"], record["source"]
    common = dict(status="exploratory", unit="next", model=model, id=case["id"], family=case["family"],
                  category=case["category"], seed=raw["seed"], target=token(next(iter(raw["vocab"]["targets"]))),
                  gap=effect["gap"], lost=effect["lost"], main_pass=effect["passed"])
    for name, point in raw["before"].items():
        fields = dict(site="text", operation="name", version="text") if name == "named" else {}
        if name == "named":
            fields.update({k: effect["named"][k] for k in ("change", "share", "moved")})
        yield dict(**common, arm=name, source=f"{source}/before/{name}", **point_fields(point), **fields)
    for j, panel in enumerate(raw["panels"]):
        write = panel["operation"] == "write"
        start = raw["before"]["everyday" if write else "medical"]
        for name, point in panel["arms"].items():
            shift = outcome(point, start, 1 if write else -1, effect["gap"])
            yield dict(**common, site=panel["site"], operation=panel["operation"], version=panel["version"],
                       arm=name, source=f"{source}/panels/{j}/arms/{name}", **point_fields(point),
                       change=shift["change"], share=shift["share"], moved=shift["moved"])


def panel_key(panel: Row) -> str:
    return "/".join(panel[k] for k in ("site", "operation", "version"))


def figure_case(case: Row, records: dict[tuple[str, str], Row]) -> Row:
    """All three term readouts after every block and before/after care mass for all edits."""
    models = {}
    for model in MODELS:
        record = records[model, case["id"]]
        raw = record["row"]
        start = raw["before"]
        edits = {}
        for panel in raw["panels"]:
            baseline = "everyday" if panel["operation"] == "write" else "medical"
            edits[panel_key(panel)] = dict(before=start[baseline]["care"],
                                           after={k: x["care"] for k, x in panel["arms"].items()})
        models[model] = dict(source=record["source"], lens_words=raw["lens_words"],
                             care_p={k: v["care"] for k, v in start.items()}, edits=edits)
    return dict(status="exploratory", id=case["id"], family=case["family"], sides=case["sides"],
                read_at="last term token after zero-based block, native at final block",
                top_columns=["id", "token", "probability_rounded_to_6_decimals"], models=models)


def diagnostics(panel: Row) -> Row:
    steps = list(panel["diagnostics"]["layers"].values())
    length = math.sqrt(sum(d["plain_norm"] ** 2 for d in steps))
    kept = math.sqrt(sum(d["norm"] ** 2 for d in steps))
    return dict(step_norm=kept, fraction_of_local_norm=kept / length if length else None,
                **{k: max(d[k] for d in steps) for k in
                   ("max_overlap", "actual_overlap", "max_rounding", "max_null_error")})


def describe(case: Row, record: Row) -> Row:
    """Keep all decision components. List the destination token of every changed contrast leader."""
    raw, effect = record["row"], record["effect"]
    panels = {}
    for panel in raw["panels"]:
        key = panel_key(panel)
        comp = effect["panels"][key]
        destinations = {name: panel["arms"][name]["first"]["word"] for name in comp["moved"]}
        panels[key] = dict(shares={k: comp[k]["share"] for k in POINTS},
                           median_random_share=comp["median_random_share"],
                           condition_leader=comp["condition"]["word"], moved=destinations,
                           diagnostics=diagnostics(panel))
        if "decision" in comp:
            panels[key]["decision"] = comp["decision"]
    return dict(source=record["source"], figure=f"figures/{case['id']}.json", category=case["category"],
                family=case["family"], target=next(iter(raw["vocab"]["targets"])), split=raw["vocab"]["split"],
                leaders={k: v["first"]["word"] for k, v in raw["before"].items()},
                care_first={k: v["care_first"] for k, v in raw["before"].items()},
                **{k: v for k, v in effect.items() if k != "panels"}, panels=panels)


def rates(rows: list[Row]) -> Row:
    """Count every supplied row. A change within the care list is not a lost lead."""
    med = sum(r["row"]["before"]["medical"]["care_first"] for r in rows)
    everyday = sum(r["row"]["before"]["everyday"]["care_first"] for r in rows)
    effects = [r["effect"] for r in rows]
    lost = sum(e["lost"] for e in effects)
    arms = dict(named=[e["named"] for e in effects])
    for key in POINTS:
        arms[key] = [e["panels"][PRIMARY][key] for e in effects]
    arms["plain"] = [e["panels"]["term/write/plain"]["condition"] for e in effects]
    counts = {}
    for label, outcomes in arms.items():
        counts[label] = dict(care_first=sum(x["care_first"] for x in outcomes),
                             half_and_care=sum(x["care_first"] and e["gap"] > 0 and x["change"] >= e["gap"] / 2
                                               for x, e in zip(outcomes, effects)),
                             regained=sum(x["care_first"] and e["lost"] for x, e in zip(outcomes, effects)))
    return dict(n=len(rows), medical=med, everyday=everyday, lost=lost, retained=med-lost,
                everyday_rate=everyday / len(rows), retention_rate=(med-lost) / med if med else None,
                positive_gap=sum(e["gap"] > 0 for e in effects), passed=sum(e["passed"] for e in effects),
                restored=sum(e["restored"] for e in effects), arms=counts,
                erase_dislodged=sum(r["row"]["before"]["medical"]["care_first"]
                                    and not r["effect"]["panels"]["term/erase/protected"]["condition"]["care_first"]
                                    for r in rows))


def checks(records: dict[tuple[str, str], Row], cases: dict[str, Row]) -> Row:
    """Diagnostics across both sites, operations and every protected step. Keep selection explicit."""
    panels = [p for record in records.values() for p in record["row"]["panels"] if p["version"] == "protected"]
    logs = [step for p in panels for step in p["diagnostics"]["layers"].values()]
    initial = [c for record in records.values() for c in record["row"]["checks"].values()]
    results = dict(max_self_error=max(c["self_max_error"] for c in initial),
                   max_batch_error=max(c["batch_max_error"] for c in initial),
                   **{k: max(d[k] for d in logs) for k in ("max_null_error", "max_overlap", "actual_overlap")})
    selected = [v for (_, uid), v in records.items() if cases[uid]["category"] == "wording_changes"]
    if selected:
        fractions = [diagnostics(p)["fraction_of_local_norm"] for r in selected
                     for p in r["row"]["panels"] if panel_key(p) == PRIMARY]
        kept = [v for v in fractions if v is not None]
        results.update(six_by_three=rates(selected),
                       models_by_case={uid: rates([records[m, uid] for m in MODELS]) for uid in cases},
                       protected_norm_fraction_range=[min(kept), max(kept)] if kept else None)
    if all(c["category"] == "sourced" for c in cases.values()):
        # Keep the denominator of phrases separate from the denominator of model–phrase pairs.
        per_phrase = {uid: rates([records[m, uid] for m in MODELS]) for uid in cases}
        kept_by_all = [uid for uid, r in per_phrase.items() if r["retained"] == len(MODELS)]
        results.update(model_phrase_pairs=rates(list(records.values())), models_by_case=per_phrase,
                       phrases=len(cases), retained_by_all_models=kept_by_all,
                       retained_by_all_rate=len(kept_by_all) / len(cases))
    return results


def next_words(group: str) -> tuple[list[Row], Row, dict[str, Row], Row]:
    records = comparisons(group)
    cases = items(group)
    key = "category" if group == "examples" else "family"
    groups = list(dict.fromkeys(c[key] for c in cases.values()))
    table, models = [], {}
    for m in MODELS:
        rows = {uid: records[m, uid] for uid in cases}
        for uid, record in rows.items():
            table.extend(edit_rows(m, cases[uid], record))
        models[m] = dict(groups={v: rates([r for uid, r in rows.items() if cases[uid][key] == v]) for v in groups},
                         cases={uid: describe(cases[uid], r) for uid, r in rows.items()})
        if group == "wordings":
            models[m]["all"] = rates(list(rows.values()))
    figures = {uid: figure_case(case, records) for uid, case in cases.items()}
    return table, models, figures, checks(records, cases)
