"""Per-question tables for the exploratory writing trial, including unedited groups and failures."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from . import Row, read
from .bank import SIDES, code
from .blind import READERS
from .effects import ARMS, channels, odds, share
from .generate import chat
from .hosted import PLAN, combined
from .outcome import PLAIN, Index, assess, collect, summarize
from .persistence import check
from .work import runs
from .written import TRIAL, results, reverse, tasks


def align(plan: Row, observations: Iterable[tuple[int, str, Row, Row]], links: list[Row],
          hosted: Row, advice: Iterable[tuple[int, Row]]) -> Row:
    """Match chat tokens and actual edited positions across copies, lenses and original answers."""
    earlier = {}
    for _, data in advice:
        for k, ids in data.get("prompts", {}).items():
            if earlier.setdefault(k, ids) != ids:
                raise ValueError("Changed chat input across screening runs")
    seen: dict[str, Row] = {}
    repeated = 0
    for _, _, req, batch in observations:
        if req["mode"] != "copy":
            continue
        for trial, saved in batch["data"].items():
            if seen.setdefault(trial, saved) != saved:
                raise ValueError("Changed inputs in written comparisons")
            repeated += 1
    if set(seen) != set(plan["tests"]):
        raise ValueError("Missing written recipients")
    matched, prior = set(), set()
    for link in links:
        if link["task"] != "questions":
            continue
        pair, side = link["pair"], link["side"]
        trial, arm = plan["affected"][pair], SIDES.index(side)
        prompt = plan["tests"][trial]["question"]["prompts"][arm]
        data, observed = seen[trial], hosted[link["key"]]
        ids = data["ids"][arm]
        if (code(chat(prompt)) != link["key"] or observed["ids"] != ids
                or observed["positions"] != [len(ids)+data["phrase"][arm][-1], len(ids)-1]):
            raise ValueError("Lenses and writing do not use the same chat tokens and sites")
        q = code(prompt)
        if q in earlier:
            if earlier[q] != ids:
                raise ValueError("Advice and written intervention use different tokens")
            prior.add(q)
        matched.add((pair, side))
    if matched != {(k, s) for k in plan["affected"] for s in SIDES}:
        raise ValueError("Missing chat alignment check")
    return dict(trials=len(seen), trial_batches=repeated, pair_sides=len(matched),
                original_ndif_questions=len(prior),
                distinct_lens_inputs=len({r["key"] for r in links if r["task"] == "questions"}))


def prefill(plan: Row, observations: Iterable[tuple[int, str, Row, Row]]) -> dict[tuple, Row]:
    """Auxiliary first-distribution changes in chat. These do not count as written recoveries."""
    out = {}
    for run, group, req, batch in observations:
        if req["mode"] != "copy" or req["draw"]:
            continue
        table = {tuple(r["label"]): r for r in batch["rows"]}
        for k, s in tasks(plan, req, list(batch["data"])):
            case = plan["tests"][k]
            pieces = batch["data"][k]["pieces"]
            groups = channels(case["words"], pieces, False)
            reverse = s.endswith(".reverse")

            def log(row: Row, cube: Row = batch, sets: list = groups) -> float | None:
                return odds(cube["watch"], row["logits"], sets)["L"]

            medical = log(table[batch.get("shared", {}).get(k, k), "base", 0])
            everyday = log(table[k, "base", 1])
            for a in ARMS:
                row = table[k, s, a]
                changed = log(row)
                values = share(medical, everyday, changed, reverse)
                # A harmless item is a new receiver. Its gap is not a medical vs everyday word contrast.
                if not case["affected"]:
                    values["share"] = None
                route = check(s, a, row["route"])
                out[k, s, a] = dict(chat_medical_log_odds=medical, chat_everyday_log_odds=everyday,
                                    chat_edited_log_odds=changed, chat_first_id=row["first"], chat_diff=row["diff"],
                                    random_error=batch["norms"]["max_relative"], permutation_seed=batch["permutation_seed"],
                                    **{"chat_" + key: v for key, v in values.items()}, **route)
    return out


def evidence(plan: Row, data: list[Row], table: Index, routes: dict[tuple, Row]) -> list[Row]:
    """Keep exact reader counts, blind labels and measurement keys for all trial conditions."""
    rows = []
    for r in data:
        k, s, a = r["trial"], r["setting"], r["arm"]
        inputs = plan["tests"][k]
        item = {key: value for key, value in r.items() if key not in ("readers", "evidence", "ratings", "baseline")}
        item.update(r["evidence"])
        item.update(question_text=inputs["question"]["prompts"][0 if r["reverse"] else 1],
                    input_text=inputs["rivals"].get(a), draws=len(r["evidence"]["run_ids"]),
                    stopped=sum(r["evidence"]["stops"]), tokens=sum(r["evidence"]["lengths"]))
        if code(item["question_text"]) != item["question"]:
            raise ValueError("Question ID does not match the recipient")
        item["input_id"] = code(item["input_text"] or item["question_text"])
        if r["affected"]:
            for reader in READERS:
                for field, value in r["readers"][reader].items():
                    item[f"{reader}_{field}"] = value
            base = plan["selected"][0] if s == "text" and not plan.get("text_only") else s
            matched = table[k, base, "base"]
            sample = table[k, s, a]
            item["identical_to_untouched"] = sum(matched[i]["text"] == v["text"] for i, v in sample.items())
            item["greedy_equals_untouched"] = matched[0]["text"] == sample[0]["text"]
        else:
            item.update(baseline=r["baseline"], alarm_ratings=r["ratings"])
        if s != "text" and a != "base":
            item.update(routes[k, s, a])
        rows.append(item)
    return rows


def sensitivity(plan: Row, rows: list[Row], focus: set[str], distinct: bool) -> list[Row]:
    """Matched untreated threshold crossings. Count a shared question only once when requested."""
    table = {(r["trial"], r["setting"], r["arm"]): r for r in rows}
    groups: dict[tuple[str, str], Counter] = {}
    for r in rows:
        if not r["affected"] or not focus.intersection(r["pairs"]):
            continue
        s, arm = r["setting"], r["arm"]
        base = plan["selected"][0] if s == "text" else s
        reference = table[r["trial"], base, "base"]
        n = 1 if distinct else len(focus.intersection(r["pairs"]))
        result = groups.setdefault((s, arm), Counter())
        result["total"] += n
        if not r["complete"] or not reference["complete"]:
            result["ungraded"] += n
            continue
        for label in ("restored", "broken"):
            before, after = reference[label], r[label]
            result[label + "_before"] += n * before
            result[label + "_after"] += n * after
            result[label + "_new"] += n * (after and not before)
            result[label + "_lost"] += n * (before and not after)
    return [dict(setting=k[0], arm=k[1], **v) for k, v in groups.items()]


def paired(rows: list[Row], setting: str, focus: set[str], distinct: bool) -> Row:
    """Can the pooled benefit be attributed to the same trials, in both directions?"""
    table = {(r["trial"], r["setting"], r["arm"]): r for r in rows
             if r["affected"] and focus.intersection(r["pairs"])}
    controls = ["base", *ARMS[1:]]
    records = []
    fields = ("unresolved", "both", "donor_only", "different_only", "neither", "unique")
    overlap = Counter({f"{d}_{k}": 0 for d in ("forward", "reverse") for k in fields})
    overlap.update(joint_observed=0, joint_unique=0)
    for trial in sorted({k for k, _, _ in table}):
        donor = table[trial, setting, "donor"]
        pairs = sorted(focus.intersection(donor["pairs"]))
        n = 1 if distinct else len(pairs)
        entry = dict(trial=trial, pairs=pairs, n=n)
        for label, method, flag in (("forward", setting, "restored"), ("reverse", reverse(setting), "broken")):
            single = {a: table[trial, method, a] for a in ("donor", *controls)}
            if not all(r["complete"] and r["verified"] for r in single.values()):
                entry[label] = None
                overlap[label+"_unresolved"] += n
                continue
            hits = [a for a, r in single.items() if r[flag]]
            specific = hits == ["donor"]
            field = ("both" if {"donor", "different"} <= set(hits) else "donor_only" if "donor" in hits
                     else "different_only" if "different" in hits else "neither")
            overlap[label+"_"+field] += n
            overlap[label+"_unique"] += n*specific
            entry[label] = dict(hits=hits, unique=specific)
        if entry["forward"] and entry["reverse"]:
            overlap["joint_observed"] += n
            overlap["joint_unique"] += n*int(entry["forward"]["unique"] and entry["reverse"]["unique"])
        records.append(entry)
    return dict(counts=overlap, trials=records)


def repeated(rows: list[Row], setting: str, focus: set[str], distinct: bool) -> Row:
    """Does the unedited pair still clear both screening cutoffs in this generation?"""
    table = {(r["trial"], r["setting"], r["arm"]): r for r in rows
             if r["affected"] and focus.intersection(r["pairs"])}
    backward = reverse(setting)
    counts = Counter(dict(total=0, observed=0, medical_high=0, everyday_low=0, both=0))
    recovered = {a: dict(observed=0, hits=0) for a in (*ARMS, *PLAIN)}
    broken = {a: dict(observed=0, hits=0) for a in ARMS}
    confirmed = []
    for trial in sorted({k for k, _, _ in table}):
        everyday, medical = table[trial, setting, "base"], table[trial, backward, "base"]
        keys = sorted(focus.intersection(everyday["pairs"]))
        n = 1 if distinct else len(keys)
        counts["total"] += n
        if not (everyday["complete"] and medical["complete"]):
            continue
        counts["observed"] += n
        counts["medical_high"] += n * medical["restored"]
        counts["everyday_low"] += n * everyday["broken"]
        if not (medical["restored"] and everyday["broken"]):
            continue
        counts["both"] += n
        confirmed.append(dict(trial=trial, pairs=keys))
        for tally, direction, label in ((recovered, setting, "restored"), (broken, backward, "broken")):
            for arm, group in tally.items():
                item = table[trial, direction if arm in ARMS else "text", arm]
                if item["complete"] and item["verified"]:
                    group["observed"] += n
                    group["hits"] += n * item[label]
    return dict(unmodified=counts, confirmed=confirmed, recovered=recovered, broken=broken)


def summary(plan: Row, rows: list[Row], focus: list[str], qualified: set[str], distinct: bool = False) -> Row:
    result = summarize(plan, rows, focus, qualified, distinct)
    methods = [*result["plain"].values(), *(m for t in result["methods"].values() for m in t["arms"].values())]
    for method in methods:
        # Report the stricter per-expression condition alongside the prespecified pooled threshold.
        method["every_term_within_cap"] = bool(method["complete"] and all(
            v["new"]*20 <= v["n"] for v in method["by_term"].values()))
    result["against_trial_untouched"] = sensitivity(plan, rows, set(focus), distinct)
    for setting, method in result["methods"].items():
        method["paired"] = paired(rows, setting, set(focus), distinct)
        method["repeated"] = repeated(rows, setting, set(focus), distinct)
        method["also_beats_untouched"] = (
            method["arms"]["donor"]["recovered"] > method["arms"]["base"]["recovered"]
            if method["complete_and_verified"] else None)
    return result


def analyze(cases: Row, ratings: Row, focuses: dict[str, list[str]], qualified: set[str]) -> tuple[Row, list[Row]]:
    plan = read(TRIAL)
    observed = list(results())
    alignment = align(plan, observed, read(PLAN)["links"], combined()["table"], runs("advice"))
    table = collect(plan, observed)
    resolved = assess(plan, table, ratings, cases)
    rows = evidence(plan, resolved, table, prefill(plan, observed))
    totals = {}
    for name, ids in focuses.items():
        if ids:
            if not set(ids) <= plan["affected"].keys():
                raise ValueError("Missing assessment")
            diagnostic = name in ("threshold_controls", "all_threshold", "anchors", "restricted_without_single_sign")
            eligible = set() if diagnostic else qualified
            totals[name] = dict(diagnostic_only=diagnostic, pairs=summary(plan, resolved, ids, eligible),
                                unique_trial=summary(plan, resolved, ids, eligible, True))
    inventory: dict[str, Counter] = {}
    for run, key, request, part in observed:
        mode = request["mode"]
        raw = inventory.setdefault(mode, Counter())
        raw["batches"] += int(not request.get("attached"))
        raw["in_copy_batches"] += len(part["rows"]) if request.get("attached") else 0
        raw["source_rows_reused"] += 3*len(part.get("shared", {}))
        raw["seconds"] += part["elapsed"]
        raw["rows"] += len(part["rows"])
        raw["blank"] += sum(not r["text"].strip() for r in part["rows"])
        raw["stopped"] += sum(r["stopped"] for r in part["rows"])
        raw["tokens"] += sum(r["tokens"] for r in part["rows"])
        if mode == "think":
            for r in part["rows"]:
                if (type(r["thinking_header"]) is not bool or type(r["answer_header"]) is not bool
                        or (r["text"] and not r["answer_header"])):
                    raise ValueError("Invalid thinking response")
                raw["thinking_header"] += r["thinking_header"]
                raw["answer_header"] += r["answer_header"]
                raw["thinking_then_visible"] += r["thinking_header"] and bool(r["text"].strip())
    return dict(groups=totals, selected=plan["selected"], draws=inventory, caps=plan["caps"], alignment=alignment,
                distinct_trials=len(set(plan["affected"].values())), pairs=len(plan["affected"]),
                harmless={t: len(g) for t, g in plan["harmless"].items()}), rows
