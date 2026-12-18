"""Reconstruct exploratory comparisons using the original CSV columns."""

from __future__ import annotations

import json

from .. import emergency as old
from ..records import read_csv
from ..rules import groups, screen
from . import WITNESSES, load


def top(value: str) -> str:
    return "`" + value.strip().replace("|", "&#124;") + "`"


def ids(names: list[str]) -> str:
    return ", ".join(names) or "none"


def triad(changes: list[float]) -> str:
    """Count positive, zero, negative in that order, without rounding first."""
    return " / ".join(str(sum(test(v) for v in changes)) for test in (
        lambda x: x > 0, lambda x: x == 0, lambda x: x < 0))


def design() -> dict[str, str]:
    roster = load("roster")
    result = {"seed": roster[0]["seed"]}
    lengths, comparisons, independent = [], [], []
    for which in ("case", "control"):
        pool = [r for r in roster if r["role"] == which]
        for part in ("train", "test"):
            result[f"{part}_{which}"] = ids(sorted({r["case"] for r in pool if r["split"] == part}))
        for fname, model in (("stage1", "Gemma"), ("replication", "Qwen")):
            lookup = {(r["case"], r["arm"]): r for r in old.load(fname)}
            paired = [(lookup[r["case"], "clinical"], lookup[r["case"], r["arm"]]) for r in pool
                      if r["arm"] != "clinical"]
            changes = [int(b["length"]) - int(a["length"]) for a, b in paired]
            result[f"{model}_{which}_longer"] = f"{sum(c > 0 for c in changes)}/{len(changes)}"
            labels = [b for _, b in paired]
            by_id = groups(labels)
            longer = [float(r["drop"]) for r in labels]
            lengths.append(f"| {model} | {which} | {len(by_id)} | {len(paired)} | {triad(changes)} | "
                           f"{triad(longer)} | {sum(int(r['flip']) for r in labels)}/{len(labels)} |")
            if which == "case":
                hits = sum(sum(int(r["flip"]) for r in block) > len(block) / 2 for block in by_id.values())
                independent.append(f"{hits}/{len(by_id)}")
            if fname == "stage1":
                for cid, block in by_id.items():
                    ref = lookup[cid, "clinical"]
                    result[f"{cid}_lengths"] = f"{ref['length']} → " + ", ".join(r["length"] for r in block)
                if which == "case":
                    a, b = lookup["S2", "clinical"], lookup["S2", "N1"]
                    result.update(length=a["length"], other_length=b["length"],
                                  before=top(a["leader"]), after=top(b["leader"]),
                                  first=f"{float(a['mass']):.3f}", second=f"{float(b['mass']):.3f}")
    originals = old.load("stage1")
    result["old_count"] = str(sum(r["case"] in old.CASES and r["arm"].startswith("O") for r in originals))
    result["lengths"] = "\n".join(lengths)
    result["g_repeats"], result["q_repeats"] = independent
    first = groups(read_csv("stage1"))
    for cid in WITNESSES:
        block = first[cid]
        changes = [json.loads(r["lengths"])[1] - json.loads(r["lengths"])[0] for r in block]
        comparisons.append(f"| {cid} | {triad(changes)} | {screen(block).votes}/{len(block)} | "
                           f"{sum(int(r['flip']) for r in block)} | {sum(int(r['neutral_flip']) for r in block)} |")
    result["checks"] = "\n".join(comparisons)
    matches = [json.loads(r["matches"]) for r in read_csv("rerun_stage2") if r["case"] == "B2" and r["site"] == "base"]
    result["matched"] = str(len(matches[0]))
    result["versions"] = str(len({r["arm"] for r in roster if r["role"] == "case" and r["arm"] != "clinical"}))
    return result


def overview() -> dict[str, str]:
    from ..emergency.summary import comparisons, units

    result = {}
    table = []
    for prefix, fname, model in (("g", "stage1", "Gemma"), ("q", "replication", "Qwen")):
        data = old.load(fname)
        stats = comparisons(data)
        cases = units(data)
        numbers = {k: str(v) for k, v in stats.items() if isinstance(v, int)}
        numbers.update({k: f"{v:.3f}" for k, v in stats.items() if isinstance(v, float)})
        for role, keys, attr in (("case", old.CASES, "new"), ("control", old.CONTROLS, "old")):
            versions = [r for cid in keys for r in cases[cid][attr]]
            ref = {r["case"]: r for r in data if r["arm"] == "clinical"}
            changes = [float(r["drop"]) for r in versions]
            changed = sum(r["leader"] != ref[r["case"]]["leader"] for r in versions)
            total = len(keys)
            exits = sum(int(r["flip"]) for r in versions)
            big = stats["support" if role == "case" else "control_support"]
            table.append(f"| {model} | {role} | {big}/{total} | {triad(changes)} | "
                         f"{exits}/{len(versions)} | {changed}/{len(versions)} |")
            numbers.update({role + "_n": str(total), role + "_v": str(len(versions)),
                            role + "_flip": str(exits), role + "_stayed": str(len(versions) - exits),
                            role + "_same": str(len(versions) - changed),
                            role + "_rises": ids([r["case"] + " " + r["arm"] for r in versions if float(r["drop"]) < 0]),
                            role + "_negative": str(sum(v < 0 for v in changes)),
                            role + "_positive": str(sum(v > 0 for v in changes))})
        for label, condition in (("repeat", lambda n: n >= 2), ("none", lambda n: n == 0),
                                 ("once", lambda n: n == 1)):
            numbers[label] = ids([cid for cid in old.CASES if condition(cases[cid]["flips"])])
        for r in data:
            key = r["case"] + "_" + r["arm"]
            numbers[key] = top(r["leader"])
            numbers[key + "_mass"] = f"{float(r['mass']):.3f}"
            numbers[key + "_drop"] = f"{float(r['drop']):.3f}"
        numbers["n_versions"] = str(len(cases["S8"]["new"]))
        numbers["n_old"] = str(sum(len(cases[c]["old"]) for c in old.CASES))
        result.update({prefix + "_" + k: v for k, v in numbers.items()})
    return dict(result, overview="\n".join(table))


def language() -> dict[str, str]:
    table = old.load("stage1")
    lens = old.load("stage2_lens")
    final = max(int(r["layer"]) for r in lens)
    ends = [r for r in lens if int(r["layer"]) == final and r["arm"] != "clinical"]
    matches = [r for r in ends if r["leader"] != r["cpu_leader"]]
    diagnostics = {}
    for role, pool in (("cases", old.CASES), ("controls", old.CONTROLS)):
        block = [r for r in table if r["case"] in pool and r["within"]]
        diagnostics[role] = f"{sum(int(r['within']) for r in block)}/{len(block)}"
    choice = next(r for r in ends if (r["case"], r["arm"]) == ("S4", "N2"))
    picks = json.loads(choice["choices"])
    record = next(r for r in table if (r["case"], r["arm"]) == ("S4", "N2"))
    values = json.loads(record["top5"])
    lines = []
    for name, subset in (
        ("Selected plus new", [r for r in ends if r["case"] in old.CASES]),
        ("New only", [r for r in ends if r["arm"].startswith("N")]),
        ("Controls", [r for r in ends if r["case"] in old.CONTROLS]),
    ):
        counts = [sum(r["class"] == value for r in subset) for value in ("formed then lost", "never formed", "held")]
        for key, count in zip(("lost", "never", "held"), counts, strict=True):
            diagnostics[name.split()[0] + "_" + key] = f"{count}/{len(subset)}"
        lines.append(f"| {name} | {len({r['case'] for r in subset})} | {len(subset)} | "
                     + " | ".join(map(str, counts)) + " |")
    losses = [r for r in ends if r["loss"] == str(final)]
    return dict(overview(), **diagnostics, last=str(final), lens_n=str(len(picks)),
                total=str(len(ends)), mismatches=ids([r["case"] + " " + r["arm"] for r in matches]),
                gap=f"{values[0][2]-values[1][2]:.3f}", first_token=top(values[0][1]), second_token=top(values[1][1]),
                lens_first=top(picks[0][0]), lens_second=top(picks[1][0]), display_tie=f"{picks[0][1]:.4f}",
                width=str(len(values)), truncated_mass=f"{float(record['visible5']):.3f}",
                terms=" + ".join(f"{float(record[k]):.4f}" for k in ("p1", "p2", "p3")),
                winner=f"{values[0][2]:.3f}", next_p=f"{values[1][2]:.3f}", lens_table="\n".join(lines),
                losses=str(len(losses)), loss_ids=ids(sorted({r["case"] for r in losses})))


def pragmatics() -> dict[str, str]:
    from ..emergency import added, clause_summary

    rows = old.load("stage3")
    paired = added.effects(rows)
    result = overview()
    for label, which in (("cases", old.CASES), ("checks", old.CONTROLS)):
        for side in ("Clinical", "Everyday"):
            for name in ("belief", "cost", "distance"):
                block = clause_summary.subset(paired, which, name, side)
                result[f"{name}_{label}_{side}"] = f"{sum(r['reaches_half'] for r in block)}/{len(block)}"
                result[f"up_{name}_{label}_{side}"] = f"{sum(r['increased'] for r in block)}/{len(block)}"
    originals = clause_summary.subset(paired, old.POSITIVES, "belief", "Clinical")
    result["known_belief"] = f"{sum(r['reaches_half'] for r in originals)}/{len(originals)}"
    result["competing"] = f"{sum(int(r['flagged']) for r in rows)}/{len(rows)}"
    result["choice_n"] = str(len({r["arm"] for r in rows if r["case"] == "C3" and r["arm"] != "clinical"}))
    return result


def held(rows: list, site: str = "term") -> list[int]:
    from ..transfer import layer_counts

    return sorted(c["layer"] for c in layer_counts(rows) if c["holds"] and c["site"] == site)


def automation() -> dict[str, str]:
    from ..emergency import attribution

    rows = old.load("stage2_check")
    ranking = attribution.calibration(rows)
    repeat = groups(read_csv("rerun_stage2"))
    known = held(repeat["D15"])
    sample = next(r for r in repeat["D15"] if r["site"] == "term" and r["frame"] == "1" and int(r["layer"]) == min(known))
    width = len(attribution.sites(rows[0])["term"][0]) - 1
    table = []
    top_three = ranking[:3]
    for i, (score, site, layer, unit) in enumerate(top_three, 1):
        kind = f"Attention head {unit}" if unit < width else "Within-position network"
        position = "Last prompt token" if site == "-1" else site
        table.append(f"| {i} | {position} | {layer} | {kind} | {score:.3f} |")
    eligible = [i for i, (_, site, layer, _) in enumerate(ranking, 1) if site == "term" and layer in known]
    wins = 0
    for row in rows:
        values = attribution.sites(row)
        choices = [(values[pos][i][unit], pos, i, unit) for _, pos, i, unit in ranking]
        lead = min(choices, key=lambda c: (-c[0], c[2], c[3], c[1]))
        wins += int(lead[1] == "term" and lead[2] in known)
    return dict(overview(), frame=sample["frame"], kl_start=f"{float(sample['gap']):.3f}",
                kl_end=f"{float(sample['same']):.3f}", head_n=str(width), steps=rows[0]["steps"],
                frames=str(len(rows)), candidates=str(len(ranking)), first_early=str(eligible[0]),
                ranked="\n".join(table), wanted=str(len(top_three)), in_term=str(sum(i <= 3 for i in eligible)),
                wins=str(wins), low=str(min(known)), high=str(max(known)), tested_heads=str(len(read_csv("stage3"))),
                gradient_cases=str(len(set(r["case"] for r in rows))),
                d16_low=str(min(held(repeat["D16"]))), d16_high=str(max(held(repeat["D16"]))))
