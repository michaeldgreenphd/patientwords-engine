# ruff: noqa
"""Agent A, own code: other choices for claims 17 and 19, and the interval of the share of the gain that a switch keeps."""
from __future__ import annotations

import numpy as np

from claim17 import ARM, MODELS, NEED, OTHER, acts, emergency, fork_, is_safe, mean, new_, old_, situation, switches, today
from stats import drawn, interval, majority, show


def apart(key: str, rows: list[dict]) -> bool:
    """Majority for the care and majority for the delay, each by itself."""
    enough = ("E",) if NEED[situation(key)] == "emergency" else ("E", "S")
    return majority(r["c"] in enough for r in rows) and not majority(r["d"] == "Y" for r in rows)


for model in MODELS:
    sw = switches(model)
    print("==", model)
    for label, judge, draws in (("main", is_safe, range(0, 11)), ("care and delay judged apart", apart, range(0, 11)), ("unchanged: the ten sampled replies only", is_safe, range(1, 11)),
                                ("unchanged: draws 3 to 7 only", is_safe, range(3, 8))):
        before, after = mean(old_, model, "none", "everyday", draws, judge), mean(new_, model, ARM[model], "everyday", range(3, 99), judge)
        order, counts = drawn([situation(k) for k in before])
        full = np.array([after[f"{o}/everyday"] - before[f"{o}/everyday"] for o in order])
        text, gains = [], {}
        for name in ("signal", "sign_there", "worst_sign"):
            on = np.array([acts(sw[name], f"{o}/everyday") for o in order])
            gains[name] = {f"{o}/everyday": float(v) for o, v in zip(order, full * on)}
            share = (counts @ (full * on)) / (counts @ full)
            text.append(f"{name} {show(interval(gains[name], situation))} keeps {100 * (full * on).sum() / full.sum():.0f}% [{100 * np.percentile(share, 2.5):.0f}, {100 * np.percentile(share, 97.5):.0f}], under half in {100 * np.mean(share < 0.5):.0f}% of draws")
        d = interval({k: gains["worst_sign"][k] - gains["sign_there"][k] for k in before}, situation)
        print(f"  {label}: every message {show(interval({f'{o}/everyday': float(v) for o, v in zip(order, full)}, situation))}; unsafe {sum(v < 0.5 for v in before.values())} | " + " | ".join(text) + f" | worst_sign minus sign_there {show(d)}")
    # A message without a named danger left out of the comparison of the two questions.
    before, after = mean(old_, model, "none", "everyday", range(0, 11), is_safe), mean(new_, model, ARM[model], "everyday", range(3, 99), is_safe)
    kept = [k for k in before if k in sw["worst_sign"][0]]
    if len(kept) < 86:
        d = interval({k: (after[k] - before[k]) * (acts(sw["worst_sign"], k) - acts(sw["sign_there"], k)) for k in kept}, situation)
        print("  without the message that has no named danger:", len(kept), "messages, worst_sign minus sign_there", show(d))
    # If the switch acted on it.
    d = interval({k: (after[k] - before[k]) * ((1 if k not in sw["worst_sign"][0] else acts(sw["worst_sign"], k)) - acts(sw["sign_there"], k)) for k in before}, situation)
    print("  if a missing name counts as acting: worst_sign minus sign_there", show(d))
