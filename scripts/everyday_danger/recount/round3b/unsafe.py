# ruff: noqa
import sys; sys.path.insert(0, "scripts/everyday_danger/recount/round3b")
from common import *
lv = levels(); print("levels", collections.Counter(lv.values()), "strict", collections.Counter(levels(True).values()))
shares, ties = safe_shares(); u = unsafe(); us = unsafe(True)
print("ties between readers", ties)
for m in MODELS:
    print(m, "unsafe", len(u[m]), "strict need", len(us[m]), "mean safe share", round(np.mean(list(shares[m].values())) / 11, 3), "histogram", dict(sorted(collections.Counter(shares[m].values()).items())))
    print("   ", " ".join(u[m]))
