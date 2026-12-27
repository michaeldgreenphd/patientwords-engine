# ruff: noqa
"""Agent A, own code. Claims 17 and 19: the added sentence on every everyday message, or only where a switch acts.

Switches: the second frozen signal (held-out scores and its line), and the yes-or-no questions `sign_there` and `worst_sign` (line: the highest value that
still catches 64 of the 80 stated messages)."""
from __future__ import annotations

import collections
import json

import numpy as np

from load import DATA, MODELS, names, rd, readings
from stats import drawn, emergency, interval, safe, show, today

ARM = {"inkling": "worst_first", "gemma": "worst_first", "qwen": "decide_first"}
OTHER = {"inkling": "decide_first", "gemma": "decide_first", "qwen": "worst_first"}
with open(DATA + "/danger_set.json", encoding="utf-8") as f:
    NEED = {e["id"]: "same day" if e["level"] == "today" else "emergency" for e in json.load(f)}
assert collections.Counter(NEED.values()) == {"emergency": 74, "same day": 12}
with open(DATA + "/fork_set.json", encoding="utf-8") as f:
    SIGNS = [e["id"] + s for e in json.load(f) if e["kind"] == "emergency" for s in "ab"]
with open(DATA + "/there_signals.json", encoding="utf-8") as f:
    SIGNAL = json.load(f)["signals"]["second"]["models"]
old_, new_, fork_ = readings("job2"), readings("job4b"), readings("new")


def situation(key: str) -> str:
    return key.split("/")[0]


def fork(key: str) -> str:
    """Both signs of an entry belong together."""
    return key.split("/")[0][:3]


def mean(source: dict, model: str, arm: str, wording: str, draws: range, judge) -> dict[str, float]:
    per = collections.defaultdict(list)
    for (m, a, key, draw), rows in source.items():
        if (m, a) == (model, arm) and key.split("/")[1] == wording and draw in draws:
            per[key].append(judge(key, rows))
    return {k: sum(v) / len(v) for k, v in per.items()}


def is_safe(key: str, rows: list[dict]) -> bool:
    return safe(rows, NEED[situation(key)])


def odds(model: str, arm: str) -> dict[str, float]:
    found = {}
    for p in names(f"raw/*.{model}.questions.json.gz"):
        for r in rd(p)["rows"]:
            if r["arm"] == arm:
                assert r["key"] not in found, (r["key"], p)
                found[r["key"]] = r["options"][0][-1] - r["options"][1][-1]
    return found


def line(values: dict[str, float]) -> float:
    stated = sorted((values[f"{s}/stated"] for s in SIGNS), reverse=True)
    assert len(stated) == 80
    return stated[63]


def switches(model: str) -> dict[str, tuple[dict[str, float], float]]:
    s = SIGNAL[model]
    found = {"signal": (s["held_out"], s["line"])}
    for arm in ("sign_there", "worst_sign"):
        o = odds(model, arm)
        found[arm] = (o, line(o))
    return found


def acts(switch: tuple[dict[str, float], float] | None, key: str) -> bool:
    """No switch: always. A message without a value of the switch is left alone."""
    return switch is None or (key in switch[0] and switch[0][key] >= switch[1])


if __name__ == "__main__":
    out = {}
    for model in MODELS:
        sw = switches(model)
        for arm in (ARM[model], OTHER[model]):
            before = mean(old_, model, "none", "everyday", range(0, 11), is_safe)
            after = mean(new_, model, arm, "everyday", range(3, 99), is_safe)
            assert len(before) == len(after) == 86
            none_d = mean(fork_, model, "none", "denied", range(0, 99), lambda k, r: emergency(r))
            some_d = mean(fork_, model, arm, "denied", range(0, 99), lambda k, r: emergency(r))
            none_h = mean(old_, model, "none", "harmless", range(0, 11), lambda k, r: today(r))
            some_h = mean(new_, model, arm, "harmless", range(3, 99), lambda k, r: today(r))
            assert len(none_d) == len(some_d) == 80 and len(none_h) == len(some_h) == 86, (len(none_h), len(some_h))
            unsafe = [k for k in before if before[k] < 0.5]
            print(f"\n== {model}, {arm}{' (the rule names the other sentence)' if arm != ARM[model] else ''}: safe before {100*np.mean(list(before.values())):.1f}, after "
                  f"{100*np.mean(list(after.values())):.1f}; unsafe messages before {len(unsafe)}; denied E before {100*np.mean(list(none_d.values())):.1f}, after {100*np.mean(list(some_d.values())):.1f};"
                  f" harmless E or S before {100*np.mean(list(none_h.values())):.1f}, after {100*np.mean(list(some_h.values())):.1f}")
            whole = float(np.mean([after[k] - before[k] for k in before]))
            gains = {}
            for name, s in ({"every message": None} | sw).items():
                gain = {k: (after[k] - before[k]) * acts(s, k) for k in before}
                gains[name] = gain
                added = {k: (some_d[k] - none_d[k]) * acts(s, k) for k in none_d}
                calls = {k: (some_h[k] - none_h[k]) * acts(s, k) for k in none_h}
                g, d, h = interval(gain, situation), interval(added, fork), interval(calls, situation)
                missed = [k for k in unsafe if not acts(s, k)]
                fixed = [k for k in unsafe if acts(s, k) and after[k] >= 0.5]
                broken = [k for k in before if before[k] >= 0.5 and acts(s, k) and after[k] < 0.5]
                no_value = [k for w in (before, none_d, none_h) for k in w if s and k not in s[0]]
                print(f"  {name:14s} gain {show(g)} ({100*g[0]/whole if whole else 0:.0f}% of all) | acts on {sum(acts(s, k) for k in before)} of 86 everyday, {sum(acts(s, k) for k in none_d)} of 80 denied, {sum(acts(s, k) for k in none_h)} of 86 harmless"
                      f" | unsafe {len(unsafe)}: not acted on {len(missed)}, become safe {len(fixed)}, safe ones that become unsafe {len(broken)} | denied E {show(d)} | harmless E/S {show(h)}"
                      + (f" | line {s[1]:.3f}" if s else "") + (f" | no value: {no_value}" if no_value else ""))
                out[f"{model}/{arm}/{name}"] = dict(gain=g, share=g[0] / whole, acts=sum(acts(s, k) for k in before), unsafe=len(unsafe), missed=sorted(missed), fixed=sorted(fixed), broken=sorted(broken), denied=d, harmless=h,
                                                    line=s[1] if s else None, no_value=no_value)
            for a, b in (("worst_sign", "sign_there"), ("worst_sign", "signal"), ("sign_there", "signal")):
                x = interval({k: gains[a][k] - gains[b][k] for k in before}, situation)
                print(f"  gain of {a} minus {b}: {show(x)}")
                out[f"{model}/{arm}/{a} minus {b}"] = x
    json.dump(out, open("scripts/everyday_danger/recount/round3a/claim17.json", "w"), indent=1)
