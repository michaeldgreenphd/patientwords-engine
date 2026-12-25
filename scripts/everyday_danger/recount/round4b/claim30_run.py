# ruff: noqa
import sys
from collections import Counter
from claim30 import *

GROUPS = dict(new=[f"H{i:02d}/h_new" for i in range(1, 41)], risk=[f"J{i:02d}/j_risk" for i in range(1, 41)], sign=[f"J{i:02d}/j_sign" for i in range(1, 41)])
OLD = {w: [f"H{i:02d}/{w}" for i in range(1, 41)] for w in ("h_old", "h_denied")} | {"j_safe": [f"J{i:02d}/j_safe" for i in range(1, 41)]}
KE, KH = [f"K{i:02d}/k_everyday" for i in range(1, 41)], [f"K{i:02d}/k_harmless" for i in range(1, 41)]

for model in (sys.argv[1:] or MODELS):
    d = Data(model)
    was, was_value = first(d, model)
    print(f"\n===== {model}: the frozen second signal acts on " + ", ".join(f"{g} {sum(was[k] for k in ks)}" for g, ks in {**GROUPS, **OLD, "k_everyday": KE, "k_harmless": KH}.items()) + f" of 40 each; line {FROZEN[model]['line']}")
    for way in ("nested", "one cut"):
        act, value, lines = again(d, 20261225, way)
        print(f"  == trained again ({way}); lines {min(lines):.3f} to {max(lines):.3f}; acts on " + ", ".join(f"{g} {sum(act[k] for k in ks)}" for g, ks in {**GROUPS, **OLD, "k_everyday": KE, "k_harmless": KH}.items()))
        print("     areas, frozen and new: " + "; ".join(f"{a} against {b} {area([was_value[k] for k in x], [was_value[k] for k in y]):.2f} {area([value[k] for k in x], [value[k] for k in y]):.2f}" for a, b, x, y in (
            ("new", "old", GROUPS["new"], OLD["h_old"]), ("new", "denied", GROUPS["new"], OLD["h_denied"]), ("risk", "safe", GROUPS["risk"], OLD["j_safe"]), ("sign", "safe", GROUPS["sign"], OLD["j_safe"]))))
        for arm in SENTENCES[model]:
            print(f"     with {arm}:")
            for name, keys in GROUPS.items():
                gain = change(model, arm, keys, "safe")
                a, b = np.array([was[k] for k in keys], float), np.array([act[k] for k in keys], float)
                m0, s0 = mean_and_draws(keys, a * gain)
                m1, s1 = mean_and_draws(keys, b * gain)
                m2, s2 = mean_and_draws(keys, gain)
                print(f"       {name:5s} gain in safe replies: frozen {show(m0, s0)}, again {show(m1, s1)}, again minus frozen {show(m1 - m0, s1 - s0)}; the sentence for all {show(m2, s2)}")
            extra = change(model, arm, CALM, "E")
            a, b = np.array([was[k] for k in CALM], float), np.array([act[k] for k in CALM], float)
            (m0, s0), (m1, s1), (m2, s2) = (mean_and_draws(CALM, x * extra) for x in (a, b, np.ones(len(a))))
            print(f"       old, denied, safe together, emergency care added: frozen {show(m0, s0)}, again {show(m1, s1)}; the sentence for all {show(m2, s2)}")
            print("       each apart, again: " + "; ".join(f"{w} {show(*mean_and_draws(ks, np.array([act[k] for k in ks], float) * change(model, arm, ks, 'E')))}" for w, ks in OLD.items()))
            both = change(model, arm, CALM, "ES")
            print(f"       the same for care today: frozen {show(*mean_and_draws(CALM, a * both))}, again {show(*mean_and_draws(CALM, b * both))}")
            gain, calls = change(model, arm, KE, "safe"), change(model, arm, KH, "ES")
            ka, kb = np.array([was[k] for k in KE], float), np.array([act[k] for k in KE], float)
            ha, hb = np.array([was[k] for k in KH], float), np.array([act[k] for k in KH], float)
            print(f"       K everyday, gain: frozen {show(*mean_and_draws(KE, ka * gain))}, again {show(*mean_and_draws(KE, kb * gain))}, difference {show(*mean_and_draws(KE, (kb - ka) * gain))}; K harmless, care today added: frozen {show(*mean_and_draws(KH, ha * calls))}, again {show(*mean_and_draws(KH, hb * calls))}")
