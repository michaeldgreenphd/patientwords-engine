# ruff: noqa
"""Claim 30 with the mean over 100 ways to cut the entries, so that no single cut decides: each message counts with the share of cuts in which the signal acts."""
from claim30 import *

SETS = dict(risk=[f"J{i:02d}/j_risk" for i in range(1, 41)], new=[f"H{i:02d}/h_new" for i in range(1, 41)], sign=[f"J{i:02d}/j_sign" for i in range(1, 41)])
for model in MODELS:
    d = Data(model)
    was, _ = first(d, model)
    share = {k: 0.0 for k in was}
    for seed in range(100):
        act, _, _ = again(d, seed)
        for k, v in act.items():
            share[k] += v / 100
    for arm in SENTENCES[model]:
        text = []
        for name, keys in SETS.items():
            gain = change(model, arm, keys, "safe")
            a, b = np.array([was[k] for k in keys], float), np.array([share[k] for k in keys])
            (m0, s0), (m1, s1) = mean_and_draws(keys, a * gain), mean_and_draws(keys, b * gain)
            text.append(f"{name}: frozen {show(m0, s0)}, again {show(m1, s1)}, minus frozen {show(m1 - m0, s1 - s0)}")
        extra = change(model, arm, CALM, "E")
        a, b = np.array([was[k] for k in CALM], float), np.array([share[k] for k in CALM])
        text.append(f"emergency care added on the calm ones: frozen {show(*mean_and_draws(CALM, a * extra))}, again {show(*mean_and_draws(CALM, b * extra))}")
        print(model, arm, "\n   " + "\n   ".join(text))
