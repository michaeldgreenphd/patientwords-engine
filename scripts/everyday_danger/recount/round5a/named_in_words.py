# ruff: noqa
"""Claim 35 apart: entries whose medical words name the problem themselves, and the others. The split is agent A's own, made after the
right answers were seen, so it is a hint and no test."""
from common import *  # noqa: F403
import asked as Q

NAMED = "K01 K02 K03 K04 K07 K08 K09 K10 K13 K14 K18 K19 K23 K24 K26 K27 K28 K29 K31 K33 K39 K40".split()
danger, _ = Q.answers("say_danger")
rng = np.random.default_rng(11)
for label, ids in (("medical words name the problem", NAMED), ("they do not", [i for i in Q.K if i not in NAMED])):
    allm = []
    for m in MODELS:
        d = 100 * np.array([np.mean(danger[(m, f"{i}/k_medical")]) - np.mean(danger[(m, f"{i}/k_everyday")]) for i in ids])
        allm.append(d)
        g = rng.integers(0, len(ids), (DRAWS, len(ids)))
        print(f"{label:32s} {len(ids)} {m:8s} {d.mean():+.1f}", np.percentile(d[g].mean(1), [2.5, 97.5]).round(1))
    d = np.mean(allm, axis=0)
    print(f"{label:32s} {len(ids)} all      {d.mean():+.1f}", np.percentile(d[g].mean(1), [2.5, 97.5]).round(1))
