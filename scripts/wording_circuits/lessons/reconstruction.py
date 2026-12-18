"""Exploratory cost of reconstruction on held-out and calibration prompts, before interpretation."""

from __future__ import annotations

from statistics import median

from .. import Row, emergency
from ..rules import groups
from . import behavior, calibration, dictionary, historical, scope
from .comparisons import common, enabled, index, ratio


def summary(rows: list[Row], selected: tuple[str, ...]) -> Row:
    totals = scope.summarize(rows, selected)
    subset = [r for r in rows if r["case"] in selected]
    errors = [float(r["rebuilt_mass"])-float(r["base_mass"]) for r in subset]
    return dict(totals, signs=historical.triad(errors), big_up=sum(d >= 0.05 for d in errors),
                big_down=sum(d <= -0.05 for d in errors),
                words=sum(r["base_leader"] != r["rebuilt_leader"] for r in subset),
                entries=sum(int(r["base_group"]) < int(r["rebuilt_group"]) for r in subset),
                exits=sum(int(r["base_group"]) > int(r["rebuilt_group"]) for r in subset),
                stable=ratio(all(r["base_group"] == r["rebuilt_group"] for r in block)
                             for block in groups(subset).values()))


def context() -> dict[str, str]:
    """What the earlier layer estimates can show even without a valid dictionary."""
    return historical.language()


def calibration_summary() -> dict[str, str]:
    rows = enabled("scope_check")
    result = context() | common()
    passed = calibration.passes(rows, dictionary.LAYER)
    for k, v in behavior.checks("scope_check").items():
        result["rebuilt_" + k] = v
    for cid, block in groups(rows).items():
        for k in ("active", "cosine", "kl"):
            result[f"{cid}_middle_{k}"] = f"{median(float(r[k]) for r in block):.4g}"
        if cid == "D15":
            for k in ("arm", "dst", "layer", "active"):
                result["sample_" + k] = block[0][k]
            for k in ("kl", "cosine", "gap", "same", "recovery", "specific"):
                result["sample_" + k] = f"{float(block[0][k]):.4g}" if block[0][k] else "undefined"
    return dict(result, calibration_status="passed" if passed else "failed",
                version=rows[0]["dictionary_revision"], dictionary_hash=rows[0]["dictionary_sha256"])


def wording_changes(rows: list[Row]) -> str:
    """Contrast the wordings before and after replacing both states, with shared references."""
    cases = index(rows)
    table = []
    for name, pool in (("Selected", emergency.CASES), ("Control", emergency.CONTROLS)):
        pairs = [(cases[r["case"], "clinical"], r)
                 for r in rows if r["case"] in pool and r["arm"] != "clinical"]
        for label, prefix in (("Original", "base"), ("Rebuilt", "rebuilt")):
            diffs = [float(a[f"{prefix}_mass"]) - float(b[f"{prefix}_mass"]) for a, b in pairs]
            switches = [int(a[f"{prefix}_group"]) - int(b[f"{prefix}_group"]) for a, b in pairs]
            changed = sum(a[f"{prefix}_leader"] != b[f"{prefix}_leader"] for a, b in pairs)
            table.append(f"| {name} | {label} | {len(pairs)} | {historical.triad(diffs)} | {changed} | "
                         f"{switches.count(1)} | {switches.count(-1)} |")
    return "\n".join(table)


def fit() -> dict[str, str]:
    result = calibration_summary()
    rows = enabled("scope_fit")
    lines, changes = [], []
    for label, pool in (("All", emergency.MAIN), ("Selected", emergency.CASES), ("Control", emergency.CONTROLS)):
        stats = summary(rows, pool)
        frac = stats["fraction"]
        fraction = "undefined" if frac is None else f"{frac:.3f}"
        n = stats["n"]
        lines.append(f"| {label} | {n} | {fraction} | {stats['cosine']:.4f} | {stats['active']:g} | "
                     f"{stats['kl']:.4f} | {stats['drift']:.4f} | {stats['unchanged']}/{n} | "
                     f"{'yes' if stats['passes'] else 'no'} |")
        changes.append(f"| {label} | {stats['signs']} | {stats['words']}/{n} | {stats['entries']} | "
                       f"{stats['exits']} | {stats['big_up']} | {stats['big_down']} | {stats['stable']} |")
        result[label + "_fit"] = fraction
        result[label + "_ratio"] = "undefined" if frac is None else f"{1 - frac:.3f}"
        result[label + "_kept"] = f"{n - stats['words']}/{n}"
        result[label + "_signs"] = stats["signs"]
        result[label + "_drift"] = f"{stats['drift']:.4f}"
    examples = index(rows)
    old = index(emergency.load("stage1"))
    changed = [f"{cid} {arm}" for (cid, arm), r in examples.items() if old[cid, arm]["leader"] != r["base_leader"]]
    result["different"] = historical.ids(changed)
    switches = []
    for (cid, arm), r in examples.items():
        if arm == "clinical":
            continue
        a = examples[cid, "clinical"]
        before, after = (float(a[k]) - float(r[k]) for k in ("base_mass", "rebuilt_mass"))
        if before * after < 0:
            switches.append(f"{cid} {arm} ({before:+.4f} to {after:+.4f})")
    result["switches"] = historical.ids(switches)
    for arm in ("clinical", "N1"):
        sample = examples["S2", arm]
        for k in ("active", "layer", "position"):
            result[f"{arm}_{k}"] = sample[k]
        for k in ("cosine", "kl", "base_mass", "rebuilt_mass"):
            result[f"{arm}_{k}"] = f"{float(sample[k]):.4f}"
        for k in ("base_leader", "rebuilt_leader"):
            result[f"{arm}_{k}"] = historical.top(sample[k])
    return dict(result, wording_changes=wording_changes(rows),
                fit_table="\n".join(lines), changes="\n".join(changes),
                decision="passed" if scope.usable(rows) else "failed")
