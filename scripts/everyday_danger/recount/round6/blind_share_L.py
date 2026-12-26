# ruff: noqa
"""L alone, with the share of the blind switch taken from all 168 new calm messages (drawn with the entries of L and M) in place of the 130 of L."""
from count import *  # noqa: F403
rng = np.random.default_rng(SEED)
L_need = [k for k in KEYS_NEW if k[0] == "L" and k in NEEDS]; calm = [k for k in KEYS_NEW if k not in NEEDS]
tab = Table(KEYS_NEW, rng); base = conditions("L")
for m in MODELS:
    gain = {k: mean(m, "danger_told", k, "safe") - mean(m, "none", k, "safe") for k in L_need}
    for s in SWITCHES:
        a, always = tab.mean(lambda k: ACT[m][s][k] * gain[k], L_need), tab.mean(gain.get, L_need)
        b = ci(a - tab.mean(lambda k: float(ACT[m][s][k]), calm) * always); r = base[m][s]
        new = verdict(ci(a), b, r["c"], r["d"])
        print(s, m, "b", r["b"], "->", b, r["verdict"], "->", new, "" if new == r["verdict"] else "CHANGED")
