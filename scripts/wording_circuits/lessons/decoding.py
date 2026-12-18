"""Compare exploratory label predictions with shuffled training labels and simple rules."""

from __future__ import annotations

import json

from .. import Row, emergency
from ..rules import groups
from . import historical, linear, probes
from .comparisons import common, enabled, index, ratio, span


def guess(row: Row, task: str) -> int:
    return int(json.loads(row["results"])[task]["score"] > 0)


def match(row: Row, task: str) -> bool:
    return guess(row, task) == probes.target(row, task)


def curve(rows: list[Row]) -> dict[int, Row]:
    result = {}
    for key, sample in groups(rows, "layer").items():
        metrics = {task: probes.summarize(sample, task) for task in linear.TASKS}
        for task in linear.TASKS[:2]:
            s = metrics[task]
            s["meets"] = linear.informative(s, metrics["arbitrary"]["balanced"])
        result[int(key)] = metrics
    return result


def format_cell(result: Row, n: int) -> str:
    return (f"{result['correct']}/{n} · {result['balanced']:.3f} · {result['shuffled']:.3f} · "
            f"{result['length']:.3f} · {'yes' if result['meets'] else 'no'}")


def term_check() -> dict[str, str]:
    results = {}
    for case, sample in groups(enabled("probe_check")).items():
        scores = probes.summarize(sample, "wording")
        for key in ("at_least", "zero", "perfect"):
            results[case + "_" + key] = str(scores[key])
        results[case + "_acc"] = f"{scores['correct']}/{len(sample)}"
        for key in ("balanced", "shuffled", "length"):
            results[case + "_" + key] = f"{scores[key]:.3f}"
        results[case + "_arbitrary"] = f"{probes.summarize(sample, 'arbitrary')['balanced']:.3f}"
        results[case + "_frames"] = str(len({r["arm"].split(".")[0] for r in sample}))
    return results


def shortcut(rows: list[Row]) -> Row:
    target = [probes.target(t, "output") for t in rows]
    rule = [int(r["case"] in emergency.CONTROLS or r["arm"] == "clinical") for r in rows]
    score = linear.balanced(target, rule)
    return dict(shortcut=ratio(a == b for a, b in zip(rule, target, strict=True)),
                shortcut_ba="undefined" if score is None else f"{score:.3f}",
                shortcut_errors=historical.ids([f"{r['case']} {r['arm']}" for r, k, v in
                                                zip(rows, target, rule, strict=True) if k != v]))


def final_table(sample: list[Row]) -> dict[str, str]:
    result = {}
    lines = []
    for case, block in groups(sample).items():
        cells = [ratio(match(r, task) for r in block) for task in linear.TASKS]
        actual = ratio(int(r["in_group"]) for r in block)
        words = ", ".join(historical.top(r["leader"]) for r in block)
        lines.append(f"| {case} | {words} | {actual} | " + " | ".join(cells) + " |")
    for role, pool in (("selected", emergency.CASES), ("controls", emergency.CONTROLS)):
        block = [r for r in sample if r["case"] in pool]
        result[role + "_cases"] = str(len({r["case"] for r in block}))
        for task in linear.TASKS:
            result[role + "_" + task] = ratio(match(r, task) for r in block)
            result[role + "_" + task + "_all"] = ratio(all(match(r, task) for r in unit)
                                                         for unit in groups(block).values())
        result[role + "_group"] = ratio(int(r["in_group"]) for r in block)
    for task in linear.TASKS[:2]:
        truth = [probes.target(r, task) for r in sample]
        for k in (0, 1):
            result[task + str(k)] = ratio(match(r, task) for r, y in zip(sample, truth, strict=True) if y == k)
    return dict(result, final_table="\n".join(lines))


def summarize() -> dict[str, str]:
    result = common() | term_check()
    study = enabled("probe")
    train = json.loads(study[0]["training"])
    curve_data = curve(study)
    start, end = min(curve_data), max(curve_data)
    rows = [r for r in study if int(r["layer"]) == end]
    n = len(rows)
    result.update(shortcut(rows))
    result.update(final_table(rows))
    old = index(emergency.load("stage1"))
    example = index(rows)
    joint = [*train, *rows]
    result.update(test=str(n), train=str(len(train)), start=str(start), end=str(end), layers=str(len(curve_data)),
                  test_positive=str(sum(int(r["in_group"]) for r in rows)), test_ties=ratio(int(r["tie"]) for r in rows),
                  train_positive=str(sum(int(r["in_group"]) for r in train)),
                  actual_repeats=ratio(r["leader"] == old[r["case"], r["arm"]]["leader"] for r in joint),
                  sums_repeat=ratio(float(r["mass"]) == float(old[r["case"], r["arm"]]["mass"]) for r in joint))
    mismatch = [r for r in joint if r["leader"] != old[r["case"], r["arm"]]["leader"]]
    a = example["S4", "N2"]
    b = old["S4", "N2"]
    starts = json.loads(a["starts"])
    result.update(max_difference=f"{max(abs(float(t['mass']) - float(old[t['case'],t['arm']]['mass'])) for t in joint):.4f}",
                  differing=historical.ids([t["case"] + " " + t["arm"] for t in mismatch]),
                  tied_first=f"{starts[2]:.4f}", tied_second=f"{starts[3]:.4f}",
                  old_first=f"{float(b['p3']):.4f}", old_second=f"{float(b['p4']):.4f}",
                  new_word=historical.top(a["leader"]), earlier_word=historical.top(b["leader"]),
                  wording_misses=historical.ids([r["case"] + " " + r["arm"] for r in rows if not match(r, "wording")]),
                  answer_misses=historical.ids([r["case"] + " " + r["arm"] for r in rows if not match(r, "output")]))
    for arm in ("clinical", "N1"):
        row = example["S2", arm]
        result[arm + "_word"] = historical.top(row["leader"])
        result[arm + "_len"] = str(row["length"])
        for task, labels in (("wording", ("everyday", "clinical")), ("output", ("outside", "inside"))):
            result[arm + "_" + task] = labels[guess(row, task)]
            result[arm + "_" + task + "_score"] = f"{json.loads(row['results'])[task]['score']:+.2f}"
    lines = []
    for i, tasks in sorted(curve_data.items()):
        lines.append(f"| {i} | {format_cell(tasks['wording'], n)} | {format_cell(tasks['output'], n)} | "
                     f"{tasks['arbitrary']['balanced']:.3f} |")
    result["curve"] = "\n".join(lines)
    for task in linear.TASKS[:2]:
        good = [i for i, v in curve_data.items() if v[task]["meets"]]
        result[task + "_good"] = span(good)
        result[task + "_runs"] = span(good, 3)
        result[task + "_n"] = f"{len(good)}/{len(curve_data)}"
        last = curve_data[end][task]
        result[task + "_at_least"] = str(last["at_least"])
        result[task + "_last"] = f"{last['correct']}/{n}"
        for name in ("balanced", "shuffled", "length", "shuffled_high"):
            result[task + "_" + name] = f"{last[name]:.3f}"
    result["arbitrary_last"] = f"{curve_data[end]['arbitrary']['balanced']:.3f}"
    return result
