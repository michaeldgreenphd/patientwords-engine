"""Summarize exploratory changes with the target unchanged, shifted or randomly perturbed."""

from __future__ import annotations

import json
from statistics import median

from .. import Row, emergency
from ..rules import groups
from . import exchange, historical, steer
from .comparisons import common, enabled, index, ratio

ARMS = ("everyday", "reference", "control", "control reference")


def part(r: Row) -> str:
    return ARMS[2 * int(r["case"] in emergency.CONTROLS) + int(r["arm"] == "clinical")]


def counts(rows: list[Row], mark: str) -> Row:
    """Read signs and thresholds from unrounded measurements, including ties."""
    delta = [float(r[f"{mark}_mass"]) - float(r["base_mass"]) for r in rows]
    flips = [int(r[f"{mark}_in_group"]) - int(r["base_in_group"]) for r in rows]
    return dict(n=len(rows), changes=sum(r[f"{mark}_leader"] != r["base_leader"] for r in rows),
                signs=historical.triad(delta), up=sum(d >= 0.05 for d in delta), down=sum(d <= -0.05 for d in delta),
                entries=flips.count(1), exits=flips.count(-1), ties=sum(int(r[f"{mark}_tie"]) for r in rows),
                retained=flips.count(0), center=f"{median(float(r[f'{mark}_mass']) for r in rows):.3f}",
                delta=f"{median(delta):+.3f}",
                warnings=sum(d <= -0.05 or k < 0 for d, k in zip(delta, flips, strict=True)))


def votes(rows: list[Row]) -> dict[str, int]:
    return dict(recovery=sum(float(r["recovery"]) >= 0.5 for r in rows if r["recovery"] not in (None, "")),
                advantage=sum(float(r["advantage"]) >= 0.25 for r in rows if r["advantage"] not in (None, "")),
                omitted=sum(r["recovery"] in (None, "") for r in rows))


def term_table(rows: list[Row]) -> str:
    """Show both controls on the original scale and keep omitted frames visible."""
    lines = []
    for r in rows:
        values = ["omitted" if r[k] in ("", None) else f"{float(r[k]):.3f}"
                  for k in ("gap", "remaining", "random_remaining", "recovery", "advantage")]
        lines.append(f"| {r['case']} | {r['arm']} | " + " | ".join(values) + " |")
    return "\n".join(lines)


def calibration() -> dict[str, str]:
    rows = enabled("steer_check")
    result = common()
    for cid, sample in groups(rows).items():
        result[cid + "_sample"] = str(len(sample))
        for k, v in votes(sample).items():
            result[cid + "_" + k] = str(v)
    sample = next(row for row in rows if row["case"] == "D15")
    for key in ("gap", "remaining", "random_remaining", "recovery", "advantage"):
        value = sample[key]
        result["term_" + key] = f"{float(value):.3f}" if value not in ("", None) else "omitted"
    return dict(result, calibration_table=term_table(rows), term_arm=sample["arm"], term_layer=sample["layer"],
                calibration_status="passed" if steer.passes(rows) else "failed",
                calibration_error=f"{max(float(r['self_error']) for r in rows):g}",
                calibration_seed=rows[0]["seed"], calibration_size=str(len(rows)))


def compare_baselines(rows: list[Row], grid: list[Row]) -> dict[str, str]:
    prior = index(emergency.load("stage1"))
    base = index(rows)
    previous = {}
    for r in grid:
        if r["direction"] == "forward":
            previous[r["case"], "clinical"] = r["source_leader"], float(r["source"])
            previous[r["case"], r["arm"]] = r["target_leader"], float(r["target"])

    def exact(k: tuple[str, str]) -> bool:
        return json.loads(base[k]["base_starts"]) == [float(prior[k][f"p{i}"]) for i in range(1, 5)]

    mismatched = [cid + " " + arm for (cid, arm), r in base.items()
                  if r["base_leader"] != prior[cid, arm]["leader"]]
    return dict(prior_mismatches=historical.ids(mismatched), zero_error=f"{max(float(r['self_error']) for r in rows):g}",
                zero_equal=ratio(float(r["self_error"]) == 0 for r in rows),
                prior_leaders=ratio(base[k]["base_leader"] == prior[k]["leader"] for k in base),
                prior_starts=ratio(exact(k) for k in base),
                prior_mass=ratio(float(base[k]["base_mass"]) == float(prior[k]["mass"]) for k in base),
                copy_leaders=ratio(base[k]["base_leader"] == previous[k][0] for k in base),
                copy_mass=ratio(float(base[k]["base_mass"]) == previous[k][1] for k in base),
                copy_max=f"{max(abs(float(base[k]['base_mass'])-previous[k][1]) for k in base):.6g}",
                prior_max=f"{max(abs(float(base[k]['base_mass'])-float(prior[k]['mass'])) for k in base):.6g}")


def warning_ids(rows: list[Row], mark: str) -> str:
    """Name each affected prompt once, even if both warning signs occur."""
    return historical.ids([
        f"{r['case']} {r['arm']}" for r in rows
        if (float(r[f"{mark}_mass"]) - float(r["base_mass"]) <= -0.05
            or int(r[f"{mark}_in_group"]) < int(r["base_in_group"]))
    ])


def word(row: Row, mark: str) -> str:
    tied = " (tie)" if int(row[f"{mark}_tie"]) else ""
    return historical.top(row[f"{mark}_leader"]) + f" {float(row[f'{mark}_mass']):.3f}" + tied


def passed(rows: list[Row]) -> bool:
    target = [r for r in rows if part(r) == "everyday"]
    others = [r for r in rows if part(r) != "everyday"]
    checks = votes(target)
    return (len(target) == 12 and len(others) == 20 and min(checks["recovery"], checks["advantage"]) >= 9
            and counts(others, "add")["warnings"] == 0)


def by_situation(rows: list[Row]) -> str:
    """Show clustering of successes at the primary strength, including partial situations."""
    seen = []
    for cid, block in groups([r for r in rows if part(r) == "everyday"]).items():
        tallies = votes(block)
        fitted = counts(block, "add")
        random = counts(block, "random")
        n = len(block)
        seen.append(f"| {cid} | {tallies['recovery']}/{n} | {tallies['advantage']}/{n} | "
                    f"{fitted['entries']} / {random['entries']} | {fitted['exits']} / {random['exits']} |")
    return "\n".join(seen)


def secondary(rows: list[Row], order: list[tuple[str, str]]) -> dict[str, str]:
    """Keep leaders and sums for the two secondary strengths available beside the main table."""
    weaker, stronger = (index([r for r in rows if r["strength"] == setting])
                        for setting in (steer.STRENGTHS[0], steer.STRENGTHS[-1]))
    lines = []
    for key in order:
        cells = [word(values[key], label) for values in (weaker, stronger) for label in ("add", "random")]
        lines.append(f"| {key[0]} {key[1]} | " + " | ".join(cells) + " |")
    high = [r for r in stronger.values() if part(r) == "everyday"]
    return dict(secondary_words="\n".join(lines), weaker=next(iter(weaker.values()))["strength"],
                stronger=high[0]["strength"], high_recovered=str(votes(high)["recovery"]),
                high_advantage=str(votes(high)["advantage"]), high_entered=str(counts(high, "add")["entries"]),
                high_status="met" if passed(list(stronger.values())) else "missed")


def summarize() -> dict[str, str]:
    result = calibration()
    detail = enabled("steer")
    grid = enabled("exchange")
    layer, solid = exchange.choose(grid)
    primary = [r for r in detail if r["strength"] == "1"]
    result.update(compare_baselines(primary, grid))
    case = index(primary)
    result.update(secondary(detail, list(case)))
    result["situations"] = by_situation(primary)
    sample = case["S2", "N1"]
    for mark in steer.READS:
        result[mark + "_reading"] = word(sample, mark)
    for key in ("gap", "recovery", "advantage", "clinical_mass", "norm", "random_norm"):
        result["example_" + key] = f"{float(sample[key]):.3f}" if sample[key] else "undefined"
    changes, rules, words = [], [], []
    for strength, rows in groups(detail, "strength").items():
        for role in ARMS:
            block = [r for r in rows if part(r) == role]
            a = counts(block, "add")
            b = counts(block, "random")
            c = counts(block, "base")
            changes.append(f"| {strength} | {role} | {len(block)} | {c['center']} | {a['center']} / {b['center']} | "
                           f"{a['changes']} / {b['changes']} | {a['entries']} / {b['entries']} | "
                           f"{a['exits']} / {b['exits']} | {a['up']} / {b['up']} | {a['down']} / {b['down']} |")
            if strength == "1":
                name = role.replace(" ", "_")
                for m, stats in (("add", a), ("random", b)):
                    result.update({name + "_" + m + "_" + k: str(v) for k, v in stats.items()})
                    result[name + "_" + m + "_warning_ids"] = warning_ids(block, m)
            if role == "everyday":
                v = votes(block)
                rules.append(f"| {strength} | {v['recovery']}/{len(block)} | {v['advantage']}/{len(block)} | "
                             f"{v['omitted']} | {a['signs']} | {b['signs']} | {'yes' if passed(rows) else 'no'} |")
                if strength == "1":
                    result.update({"main_" + k: str(n) for k, n in v.items()})
                    result["units"] = ratio(all(float(r["add_mass"]) > float(r["base_mass"]) for r in unit)
                                            for unit in groups(block).values())
    for r in primary:
        words.append(f"| {r['case']} {r['arm']} | " + " | ".join(word(r, mark) for mark in steer.READS) + " |")
    return dict(result, layer=str(layer), selection="reached the training criterion" if solid else "was a fallback",
                main="met" if passed(primary) else "missed", scenarios=str(len(primary)), rows=str(len(detail)),
                changes="\n".join(changes), criteria="\n".join(rules), words="\n".join(words))
