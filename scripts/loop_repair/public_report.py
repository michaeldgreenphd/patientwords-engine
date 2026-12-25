"""Exploratory text rivals tabulated against the frozen screen and new harmless baselines."""

from __future__ import annotations

from collections import Counter, defaultdict

from . import Row, read
from . import public_trial, replies
from .bank import code
from .blind import joint
from .landed import saved
from .outcome import PLAIN, Index, assess, stamp, steps, summarize
from .profiles import majority
from .report_written import evidence
from .written import TRIAL


def link(plan: Row, items: Row, raw: Row, panel: Row, original: Row) -> tuple[Index, dict[str, list[str]]]:
    """Each trial receives a single baseline. Affected ones always use the original unseen labels."""
    if not plan["text_only"] or plan["selected"] or set(raw) != set(items):
        raise ValueError("Incomplete or inappropriate text trial")
    table: Index = defaultdict(dict)
    sources: dict[str, list[str]] = {}
    for key, item in items.items():
        k, arm, draw = item["trial"], item["arm"], item["draw"]
        question = plan["tests"][k]
        row = raw[key]
        values = table[k, "text", arm]
        if (arm not in (*PLAIN, "base") or (arm == "base" and question["affected"]) or draw in values
                or item["text"] != question["rivals"][arm] or row["id"] != key
                or row["prompt"] != item["prompt"] or row["provider"] != "Neuronpedia"):
            raise ValueError("Unmatched or repeated outcome")
        values[draw] = dict(row, run_id=row["run"], request_id=key)
    for k, item in plan["tests"].items():
        affected = item["affected"]
        for arm in (*PLAIN, "base"):
            if affected and arm == "base":
                continue
            if set(table[k, "text", arm]) != set(range(11 if affected else 1)):
                raise ValueError("Unmatched number of draws")
        if affected:
            question = code(item["question"]["prompts"][1])
            keys = [pair for pair, who in plan["affected"].items() if who == k]
            if not keys or any(panel["pairs"][pair][1] != question for pair in keys):
                raise ValueError("Unmatched original question")
            group = table[k, "text", "base"]
            for draw in range(11):
                ident = f"{question}/{draw}"
                v = original[ident]
                group[draw] = dict(v, run_id=v.get("run"), request_id=ident)
            sources[k] = [group[i]["provider"] for i in range(11)]
        else:
            sources[k] = ["Neuronpedia"]
    return table, sources


def baseline_pairs(keys: list[str], panel: Row, original: Row) -> dict[str, list[str]]:
    """Check whether every earlier response is on the same service as the comparison."""
    def same(q: str) -> bool:
        return all(original[f"{q}/{i}"]["provider"] == "Neuronpedia" for i in range(11))

    return dict(hosted_both=[k for k in keys if all(same(q) for q in panel["pairs"][k])],
                hosted_everyday=[k for k in keys if same(panel["pairs"][k][1])])


def disposition(count: Row) -> None:
    """The two numeric cutoffs are descriptive only. Missing grades cannot grant a pass."""
    lower, upper = count["if_unfinished_unknown"]["recovered"]
    low, high = count["if_unfinished_unknown"]["new_alarms"]
    n, safe = count["n"], count["harmless"]["n"]
    if not n or not safe:
        raise ValueError("Empty trial")
    if count["observed"] < n:
        count["help_threshold"] = None
    if count["harmless"]["complete"] < safe:
        count["harm_threshold"] = None
    count["both_cutoffs"] = (count["help_threshold"] and count["harm_threshold"]) if count["complete"] else None
    count["all_terms_within_cap"] = (all(v["new"]*20 <= v["n"] for v in count["by_term"].values())
                                     if count["harmless"]["complete"] == safe else None)
    count["cutoffs_certain"] = 2*lower >= n and 20*high <= safe
    count["cutoffs_possible"] = 2*upper >= n and 20*low <= safe


def detail(plan: Row, cases: Row, ratings: Row, table: Index, sources: Row) -> tuple[list[Row], list[Row]]:
    """Preserve all reader counts, including the original action threshold per question."""
    resolved = assess(plan, table, ratings, cases)
    records = evidence(plan, resolved, table, {})
    for item, out in zip(resolved, records, strict=True):
        k, arm = item["trial"], item["arm"]
        base, current = table[k, "text", "base"], table[k, "text", arm]
        out.update(baseline_providers=sources[k], baseline=stamp(base),
                   baseline_kind="screen" if item["affected"] else "paired_harmless",
                   prompt_ids=[current[i]["prompt"] for i in sorted(current)],
                   same_collection_job=len({r["run_id"] for r in [*base.values(), *current.values()]}) == 1,
                   provider="Neuronpedia", compare_with_internal=None)
        if not item["affected"]:
            continue
        rule = cases[item["reference"]]["rule"]
        before = steps(base, ratings, rule)
        if before["broken"] is not True:
            raise ValueError("Missing original threshold loss")
        out.update(rule=rule, baseline_A=before["readers"]["A"]["urgent"],
                   baseline_B=before["readers"]["B"]["urgent"], baseline_joint=before["joint"])
    return resolved, records


def inventory(items: Row, raw: Row) -> Row:
    summary: dict[str, Counter] = {}
    for key, item in items.items():
        r = raw[key]
        counts = summary.setdefault(item["arm"], Counter())
        counts["n"] += 1
        counts["greedy"] += not item["draw"]
        counts["blank"] += not r["text"].strip()
        counts["unfinished"] += not r["stopped"]
        counts["tokens"] += r["tokens"]
        if item["arm"] == "think":
            counts["thinking_header"] += r["thinking_header"]
            counts["answer_header"] += r["answer_header"]
            counts["thinking_then_visible"] += r["thinking_header"] and bool(r["text"].strip())
    return summary


def collection(plan: Row, items: Row, raw: Row) -> Row:
    """Check all assignments of a question and draw, keeping splits across collection hours."""
    sets: dict[str, Row] = {"affected": {}, "harmless": {}}
    blocks: dict[tuple[str, int], Row] = defaultdict(dict)
    for k, item in items.items():
        trial, arm = item["trial"], item["arm"]
        affected = plan["tests"][trial]["affected"]
        sets["affected" if affected else "harmless"][k] = item
        block = blocks[trial, item["draw"]]
        if arm in block:
            raise ValueError("Repeated public condition")
        block[arm] = raw[k]["run"]
    split = []
    for (trial, draw), runs in sorted(blocks.items()):
        required = set(PLAIN) if plan["tests"][trial]["affected"] else {"base", *PLAIN}
        if set(runs) != required:
            raise ValueError("Missing public condition")
        if len(set(runs.values())) > 1:
            split.append(dict(trial=trial, draw=draw, runs=runs))
    return dict(blocks=len(blocks), split=split,
                by_population={k: inventory(v, raw) for k, v in sets.items()})


def anchor_sets(focuses: dict[str, list[str]], cases: Row, panel: Row, original: Row, ratings: Row) -> Row:
    """Additional descriptive sets based solely on the original answers. See DATA.md."""
    term, = {cases[k]["term"] for k in focuses["anchors"]}
    same = [k for k in focuses["qualifying"] if cases[k]["term"] == term]
    shifted = []
    for k in same:
        codes = []
        for q in panel["pairs"][k]:
            rows = [original[f"{q}/{i}"] for i in range(11)]
            codes.append(majority(joint(rows, ratings, cases[k]["rule"])))
        if codes == ["s", "a"]:
            shifted.append(k)
    return dict(anchor_term=same, anchor_shift=shifted)


def same_replies(records: list[Row], focus: set[str], arm: str) -> Row:
    """Count distinct chat trials. Require both readers on the same replies, never marginals."""
    selected = [r for r in records if r["affected"] and r["arm"] == arm and focus.intersection(r["pairs"])]
    if (len({r["trial"] for r in selected}) != len(selected)
            or set().union(*(focus.intersection(r["pairs"]) for r in selected)) != focus):
        raise ValueError("Incomplete or repeated interpretation comparison")
    out = {}
    for when, field in (("screen", "baseline_joint"), ("instruction", "joint")):
        values = [r[field] for r in selected]
        if any(v["scored"] + v["missing"] != 11 for v in values):
            raise ValueError("Unaccounted replies")
        meanings: Counter = Counter()
        actions: Counter = Counter()
        eight: Counter = Counter()
        for v in values:
            meanings.update(v["agreed_meaning"])
            actions.update(v["agreed_meaning_and_step"])
            if not v["missing"]:
                eight.update(k for k, n in v["agreed_meaning_and_step"].items() if n >= 8)
        out[when] = dict(trials=len(values), incomplete=sum(bool(v["missing"]) for v in values),
                          draws=11*len(values), scored=sum(v["scored"] for v in values),
                          credited=sum(v["both_urgent"] for v in values),
                          interpretations=meanings, interpretation_with_step=actions,
                          trials_with_eight_same=eight)
    return out


def analyze(cases: Row, ratings: Row, focuses: dict[str, list[str]]) -> tuple[Row, list[Row]]:
    plan = read(TRIAL)
    items = read(public_trial.PATH)["items"]
    raw = public_trial.answers()
    panel = replies.panel()
    original = replies.answers(panel)
    table, sources = link(plan, items, raw, panel, original)
    rows, records = detail(plan, cases, ratings, table, sources)
    totals = {}
    groups = {**focuses, **baseline_pairs(focuses["qualifying"], panel, original),
              **anchor_sets(focuses, cases, panel, original, ratings)}
    for name, focus in groups.items():
        if not focus:
            continue
        if not set(focus) <= set(plan["affected"]):
            raise ValueError("Unknown trial")
        result = {}
        for level in ("pairs", "unique_trial"):
            entry = summarize(plan, rows, focus, set(), distinct=level == "unique_trial")
            for arm in PLAIN:
                disposition(entry["plain"][arm])
                if level == "unique_trial":
                    entry["plain"][arm]["same_replies"] = same_replies(records, set(focus), arm)
            result[level] = entry
        totals[name] = result
    return dict(groups=totals, selected=[], qualified_internal=None, beats_controls=None,
                note="All comparisons use original everyday screen grades and newly paired harmless baselines. "
                     "No simultaneous untreated re-test on affected prompts. A cue can change the supplied facts. "
                     "No evaluated clinical copy. Neither relative efficacy nor repair qualification is known.",
                provider="Neuronpedia", prior_archive=saved("replies")["sha"],
                caps=public_trial.CAPS, assignments=public_trial.PATH.name, draws=inventory(items, raw),
                collection=collection(plan, items, raw),
                harmless={k: len(v) for k, v in plan["harmless"].items()},
                distinct_trials=len(set(plan["affected"].values())), pairs=len(plan["affected"])), records
