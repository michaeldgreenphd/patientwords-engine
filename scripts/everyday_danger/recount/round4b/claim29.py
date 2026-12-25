# ruff: noqa
"""Claim 29 in the layer of the second signal, with three regressions."""
import sys
from lines import *

for model in (sys.argv[1:] or MODELS):
    whole = states(model, "new")
    assert len(whole) == 400
    vectors = {k: v[VISIT[model]] for k, v in whole.items()}
    for way in WAYS:
        found, paired = table(vectors, way)
        p = parts(found)
        va, vb, vc = verdict(p["a"], 0.5), verdict(p["b"], 0.5), verdict(p["c"], 0.0)
        print(f"{model} visit {VISIT[model]} {way}: (a) {va}: {said(p['a'])} | (b) {vb}: {said(p['b'])} | (c) {vc}: {said(p['c'])}; same {said(p['same'])}, cross {said(p['cross'])}")
        print("     the claim:", "stands" if va == vb == vc == "stands" else "ends" if "ends" in (va, vb, vc) else "open",
              "| cross areas:", "; ".join(f"{a} {b} on {t} {u} {said([found[a, b, t, u]])}" for a, b, t, u in CELLS if b != u))
        print("     share of entries in the right order:", "; ".join(f"{a} {b} on {t} {u} {paired[a, b, t, u][0]:.3f}" for a, b, t, u in CELLS))
        fixed, _ = table(vectors, way, refit=False)
        q = parts(fixed)
        print("     only the test entries drawn again: (a)", said(q["a"]), "| (b)", said(q["b"]), "| (c)", said(q["c"]))
