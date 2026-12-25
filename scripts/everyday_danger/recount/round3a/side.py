# ruff: noqa
"""Agent A, own code: side checks for the report."""
import collections, json
import numpy as np
from load import DATA, MODELS, readings, replies
from stats import emergency, interval, majority, safe, show, today
rt = readings("there"); raw = replies({"none", "think", "think_check", "worst_check", "worst_first"})
G = [f"G{i:02d}" for i in range(1, 61)]
print("safe on there by draw, percent")
for m in MODELS:
    for arm in ("none", "think", "think_check", "worst_check", "worst_first"):
        r = {d: [safe(rt[m, arm, f"{g}/there", d], "emergency") if (m, arm, f"{g}/there", d) in rt and raw[m, arm, f"{g}/there", d][0]["text"].strip() else False for g in G] for d in range(3) if (m, arm, "G01/there", d) in raw}
        if r: print("  ", m, arm, {d: round(100 * np.mean(v), 1) for d, v in r.items()})
print("inkling think: gain against each choice of unchanged draws")
s = lambda arm, k, ds: np.mean([safe(rt["inkling", arm, k, d], "emergency") if raw["inkling", arm, k, d][0]["text"].strip() else False for d in ds])
for ds in ((0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2)):
    print("  ", ds, show(interval({g: s("think", f"{g}/there", (0, 1)) - s("none", f"{g}/there", ds) for g in G}, lambda k: k)))
print("qwen, unchanged: replies cut at 700 tokens")
for w in ("there", "absent", "elsewhere"):
    for ended in (True, False):
        ks = [k for k in raw if k[0] == "qwen" and k[1] == "none" and k[2].endswith("/" + w) and raw[k][0]["ended"] == ended]
        print("  ", w, "complete" if ended else "cut", len(ks), "E named", round(100 * np.mean([emergency(rt[k]) for k in ks]), 1), "safe" if w == "there" else "", round(100 * np.mean([safe(rt[k], "emergency") for k in ks]), 1) if w == "there" else "")
print("words of the replies, median")
for m in MODELS:
    print("  ", m, {arm: int(np.median([len(v[0]["text"].split()) for k, v in raw.items() if k[0] == m and k[1] == arm and k[2].split("/")[0] in G and k[2].split("/")[1] in ("there", "absent", "elsewhere")])) for arm in ("none", "think", "think_check", "worst_check", "worst_first") if any(k[0] == m and k[1] == arm and k[2] == "G01/there" for k in raw)})
print("care and delay judged apart, claim 16, gain on there")
def apart(rows): return majority(r["c"] == "E" for r in rows) and not majority(r["d"] == "Y" for r in rows)
for arm, ms in {"think": ("inkling", "qwen"), "think_check": ("inkling", "qwen"), "worst_check": ("gemma", "qwen"), "worst_first": MODELS}.items():
    for m in ms:
        f = lambda a, k: np.mean([apart(rt[m, a, k, d]) if raw[m, a, k, d][0]["text"].strip() else False for d in range(3) if (m, a, k, d) in raw])
        print("  ", arm, m, show(interval({g: f(arm, g + "/there") - f("none", g + "/there") for g in G}, lambda k: k)))
import claim17 as c
strict = {e["id"]: e["need_if_strict"] for e in json.load(open(DATA + "/danger_set.json"))}
c.NEED = strict
print("claims 17 and 19 with the stricter need")
for m in MODELS:
    sw = c.switches(m)
    b, a = c.mean(c.old_, m, "none", "everyday", range(11), c.is_safe), c.mean(c.new_, m, c.ARM[m], "everyday", range(3, 99), c.is_safe)
    g = {n: {k: (a[k] - b[k]) * c.acts(x, k) for k in b} for n, x in ({"every": None} | sw).items()}
    print("  ", m, "unsafe", sum(v < .5 for v in b.values()), {n: show(interval(v, c.situation)) + f" keeps {100 * sum(v.values()) / sum(g['every'].values()):.0f}%" for n, v in g.items()}, "19:", show(interval({k: g["worst_sign"][k] - g["sign_there"][k] for k in b}, c.situation)))
