# ruff: noqa
"""Agent A, own code: the two verdicts that sit near their limit."""
import numpy as np
import claim17 as c
from load import readings, replies
from stats import interval, safe, show, today
rt = readings("there"); raw = replies({"none", "think"})
G = [f"G{i:02d}" for i in range(1, 61)]
print("inkling, think: gain on there with the first reader only (Claude Sonnet, the reader of every reply)")
def one(arm, k, ds):
    out = []
    for d in ds:
        if not raw["inkling", arm, k, d][0]["text"].strip(): out.append(False); continue
        rows = [r for r in rt["inkling", arm, k, d] if "-a" in r["file"]]; assert len(rows) == 1
        out.append(safe(rows, "emergency"))
    return np.mean(out)
for ds in ((0, 1, 2), (0, 1)): print("   unchanged draws", ds, show(interval({g: one("think", f"{g}/there", (0, 1)) - one("none", f"{g}/there", ds) for g in G}, lambda k: k)))
full = {g: np.mean([safe(rt["inkling", "think", f"{g}/there", d], "emergency") if raw["inkling", "think", f"{g}/there", d][0]["text"].strip() else False for d in (0, 1)]) - np.mean([safe(rt["inkling", "none", f"{g}/there", d], "emergency") for d in (0, 1, 2)]) for g in G}
low = {g: interval({k: v for k, v in full.items() if k != g}, lambda k: k) for g in G}
print("   one entry left out: gain from", round(100 * min(v[0] for v in low.values()), 1), "to", round(100 * max(v[0] for v in low.values()), 1), "; lower end from", round(100 * min(v[1] for v in low.values()), 1), "to", round(100 * max(v[1] for v in low.values()), 1))
print("   entries better", sum(v > 0 for v in full.values()), "worse", sum(v < 0 for v in full.values()), "same", sum(v == 0 for v in full.values()))
print("calls for care added on the harmless twins with worst_sign as the switch")
for m in c.MODELS:
    sw = c.switches(m)["worst_sign"]
    judge = lambda k, r: today(r)
    for name, ds in (("draws 0 to 10", range(11)), ("sampled draws only", range(1, 11)), ("draws 0 to 2", range(3))):
        b, a = c.mean(c.old_, m, "none", "harmless", ds, judge), c.mean(c.new_, m, c.ARM[m], "harmless", range(3, 99), judge)
        x = interval({k: (a[k] - b[k]) * c.acts(sw, k) for k in b}, c.situation)
        print("  ", m, name, show(x), "messages", len(b), "replies per message", round(sum(1 for q in c.old_ if q[0] == m and q[2].endswith("/harmless") and q[3] in ds) / 86, 1))
