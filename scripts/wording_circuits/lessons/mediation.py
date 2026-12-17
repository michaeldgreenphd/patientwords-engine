"""Exploratory mediation and interchange. Compute layer gates without tuning on test cases."""

from __future__ import annotations

from collections.abc import Iterable

from .. import Row, emergency
from ..records import read_csv
from ..rules import groups, layer_results
from ..transfer import layer_counts
from . import exchange, historical, split
from .comparisons import common, enabled, index, ratio, span

DIRECTIONS = ("forward", "reverse")
POOLS = ("test", "control", "train")


def earlier() -> dict[str, str]:
    from .causal import barriers

    result = barriers()
    first, repeat = (groups(read_csv(k)) for k in ("stage2", "rerun_stage2"))
    original = [c for cid, rows in first.items() if cid != "I20" for c in layer_results(rows, False)]
    enough = [c for c in original if c["votes"] >= 9]
    result.update(first_pass=f"{len(enough)}/{len(original)}", most_quiet=str(max(c["low"] for c in enough)),
                  first_both=ratio(c["holds"] for c in original),
                  original_control=ratio(c["holds"] for c in layer_results(first["I20"], False)),
                  rerun_control=str(len(repeat.get("I20", []))))
    lines = []
    for cid in ("D15", "D16"):
        cells = layer_counts(repeat[cid])
        for site, block in groups(cells, "site").items():
            hits = [c["layer"] for c in block if c["holds"]]
            lines.append(f"| {cid} | {site} | {len(block)} | {block[0]['dropped']}/{block[0]['n']} | "
                         f"{len(hits)}/{len(block)} | {span(hits)} |")
            result[f"{cid}_{site}"] = span(hits)
    return dict(result, earlier="\n".join(lines))


def partition(rows: list[Row]) -> dict[str, dict[str, list[Row]]]:
    held = split("test")
    result = {s: {d: [] for d in DIRECTIONS} for s in POOLS}
    for r in rows:
        key = "control" if r["case"] in emergency.CONTROLS else "test" if r["case"] in held else "train"
        result[key][r["direction"]].append(r)
    return result


def score(rows: list[Row]) -> Row:
    tally = exchange.counts(rows)
    tally.update(entries=sum(int(r["same_group"]) > int(r["target_group"]) for r in rows),
                 exits=sum(int(r["same_group"]) < int(r["target_group"]) for r in rows),
                 word_changes=sum(r["same_leader"] != r["target_leader"] for r in rows),
                 rises=sum(float(r["same"]) - float(r["target"]) >= 0.05 for r in rows),
                 falls=sum(float(r["target"]) - float(r["same"]) >= 0.05 for r in rows),
                 donor=sum(int(r["same_group"]) == int(r["source_group"]) for r in rows))
    tally["qualifies"] = tally["n"] == 12 and min(tally["recovered"], tally["specific"]) >= 9
    return tally


def decide(pair: list[Row], controls: list[Row]) -> Row:
    """Apply the conjunction at one layer. Never count controls in the case comparison."""
    if len(pair) != 2 or len(controls) != 2:
        raise ValueError("Need both directions")
    combined = {k: sum(side[k] for side in pair) for k in ("matches", "retained", "always", "donor", "n")}
    two_way = all(a["qualifies"] for a in pair)
    enough = all(a["n"] == 12 and a["matches"] >= 9 for a in pair)
    stable = all(a["n"] == 8 and a["matches"] >= 7 for a in controls)
    better = combined["matches"] > max(combined["retained"], combined["always"])
    return dict(**combined, two_way=two_way, enough=enough, stable=stable, better=better,
                joint=two_way and enough and stable and better)


def grid(rows: list[Row]) -> dict[int, Row]:
    result = {}
    for key, sample in sorted(groups(rows, "layer").items(), key=lambda pair: int(pair[0])):
        subsets = partition(sample)
        scores = {name: [score(data[d]) for d in DIRECTIONS] for name, data in subsets.items()}
        result[int(key)] = dict(**scores, gate=decide(scores["test"], scores["control"]))
    return result


def showcase(rows: list[Row], layer: int) -> dict[str, str]:
    """The same forward held-out example in three lessons."""
    data = [r for r in rows if int(r["layer"]) == layer]
    result = dict(chosen=str(layer))
    for d in DIRECTIONS:
        r = next(r for r in data if r["case"] == "S2" and r["arm"] == "N1" and r["direction"] == d)
        for k in (*exchange.DETAILS, "gap", "recovery", "specific"):
            result[f"{d}_{k}"] = "undefined" if r[k] in ("", None) else f"{float(r[k]):.3f}"
        for k in exchange.DETAILS:
            result[f"{d}_{k}_word"] = historical.top(r[k + "_leader"])
            result[f"{d}_{k}_category"] = "inside" if int(r[k + "_group"]) else "outside"
        result.update(other=r["donor"])
        for k in ("dst", "src_same", "src_clean", "src_corrupt"):
            result[f"{d}_{k}"] = str(r[k])
    return result


def parts(values: Iterable[Row], field: str) -> str:
    return " / ".join(str(a[field]) for a in values)


def layer_table(stats: dict[int, Row], abstraction: bool) -> str:
    lines = []
    for i, data in stats.items():
        test = data["test"]
        controls = data["control"]
        gate = data["gate"]
        if abstraction:
            line = (f"{parts(test, 'matches')} | {parts(controls, 'matches')} | {gate['matches']} | "
                    f"{gate['retained']} | {gate['always']} | {gate['donor']} | {'yes' if gate['joint'] else 'no'}")
        else:
            line = (f"{parts(test, 'recovered')} | {parts(test, 'specific')} | "
                    f"{parts(controls, 'recovered')} | {parts(controls, 'specific')} | "
                    f"{parts(data['train'], 'recovered')} | {parts(data['train'], 'specific')} | "
                    f"{'yes' if gate['two_way'] else 'no'}")
        lines.append(f"| {i} | {line} |")
    return "\n".join(lines)


def layer_details(rows: list[Row], layer: int) -> dict[str, str]:
    result = {}
    notices, situations = [], []
    subsets = partition([r for r in rows if int(r["layer"]) == layer])
    for group, by_dir in subsets.items():
        for d in DIRECTIONS:
            block = by_dir[d]
            stats = score(block)
            key = f"{group}_{d}_"
            result.update({key + k: str(v) for k, v in stats.items()})
            changes = [float(r["same"]) - float(r["target"]) for r in block]
            result[key + "signs"] = historical.triad(changes)
            result[key + "ties"] = ratio(int(r["same_tie"]) for r in block)
            result[key + "dropped_ids"] = historical.ids([
                r["case"] + " " + r["arm"] for r in block if not r["recovery"]])
            result[key + "same"] = str(len(block) - stats["entries"] - stats["exits"])
            notices.append(f"| {group} | {d} | {len(block)} | {historical.triad(changes)} | {stats['word_changes']} | "
                           f"{stats['entries']} | {stats['exits']} | {stats['rises']} | {stats['falls']} |")
            result[key + "units"] = str(len(groups(block)))
            result[key + "all"] = ratio(all(int(r["same_group"]) == int(r["predicted"]) for r in part)
                                        for part in groups(block).values())
        for cid, values in groups(by_dir["forward"] + by_dir["reverse"]).items():
            a, b = [score(part) for part in groups(values, "direction").values()]
            situations.append(f"| {group} | {cid} | {a['matches']}/{a['n']} | {b['matches']}/{b['n']} | "
                              f"{a['retained']} / {b['retained']} | {a['donor']} / {b['donor']} |")
    held = subsets["test"]["forward"] + subsets["test"]["reverse"]
    competing = [r for r in held if int(r["predicted"]) != int(r["source_group"])]
    marked = ratio(int(r["same_group"]) == int(r["predicted"]) for r in competing) if competing else "undefined"
    result.update(changes="\n".join(notices), situations="\n".join(situations),
                  disagreements=f"{len(competing)}/{len(held)}", proposal_wins=marked,
                  disagree_ids=historical.ids([r["case"] + " " + r["arm"] + " " + r["direction"] for r in competing]))
    return result


def study() -> dict[str, str]:
    rows = enabled("exchange")
    chosen, passed = exchange.choose(rows)
    stats = grid(rows)
    last = max(stats)
    result = common() | showcase(rows, chosen) | layer_details(rows, chosen)
    for j, d in enumerate(DIRECTIONS):
        result[d + "_held"] = span(i for i, a in stats.items() if a["test"][j]["qualifies"])
        result[d + "_n"] = ratio(a["test"][j]["qualifies"] for a in stats.values())
    for key in ("two_way", "enough", "stable", "better", "joint"):
        result[key] = span(i for i, a in stats.items() if a["gate"][key])
        result[key + "_before"] = ratio(a["gate"][key] for i, a in stats.items() if i < last)
    result["earlier_joint"] = span(i for i, a in stats.items() if i < last and a["gate"]["joint"])
    for i, name in ((last, "last"), (chosen, "chosen")):
        for k, v in stats[i]["gate"].items():
            result[f"{name}_{k}"] = str(v) if type(v) is int else "met" if v else "missed"
    initial, final = ([r for r in rows if int(r["layer"]) == j] for j in (min(stats), last))
    old = index(emergency.load("stage1"))
    base = {}
    for row in initial:
        if row["direction"] != "forward":
            continue
        base[row["case"], row["arm"]] = (row["target_leader"], float(row["target"]))
        base[row["case"], "clinical"] = (row["source_leader"], float(row["source"]))
    baseline = partition(initial)
    for key, sample in baseline.items():
        both = sample["forward"] + sample["reverse"]
        result[key + "_predicted"] = ratio(int(r["source_group"]) == int(r["predicted"]) for r in both)
        result[key + "_base_sign"] = historical.triad([float(r["gap"]) for r in sample["forward"]])
        result[key + "_repeated"] = ratio(int(r["source_group"]) != int(r["target_group"]) for r in sample["forward"])
    return dict(result, last=str(last), layers=str(len(stats)), rows=str(len(rows)),
                donors=str(len(exchange.DETAILS) - 2), post_modes=historical.ids(sorted({r["mode"] for r in rows})),
                last_word=ratio(r["same_leader"] == r["source_leader"] for r in final),
                last_match=ratio(int(r["same_group"]) == int(r["source_group"]) for r in final),
                last_delta=f"{max(abs(float(r['same']) - float(r['source'])) for r in final):.6g}",
                old_leaders=ratio(word == old[k]["leader"] for k, (word, _) in base.items()),
                old_sums=ratio(mass == float(old[k]["mass"]) for k, (_, mass) in base.items()),
                old_max=f"{max(abs(mass - float(old[k]['mass'])) for k, (_, mass) in base.items()):.6g}",
                selection="passed the training rule" if passed else "came from the diagnostic fallback",
                counts=layer_table(stats, False), accuracy=layer_table(stats, True))


def combined() -> dict[str, str]:
    return earlier() | study()
