# ruff: noqa
"""Beside claim 30: the model's own answers to `sign_there` and `need_now` in place of the state, trained and cut in the same way."""
import sys
from collections import Counter
import claim30
from claim30 import *

RISK = [f"J{i:02d}/j_risk" for i in range(1, 41)]
NEWS = [f"H{i:02d}/h_new" for i in range(1, 41)]


def odds(model):
    out = {}
    for name in ("fix-05-1", {"inkling": "fix-14-1-1", "gemma": "fix-14-2-1", "qwen": "fix-14-3-1"}[model]):
        for r in load(f"{RAW}{name}.{model}.questions.json.gz")["rows"]:
            if r["arm"] in ("sign_there", "need_now"):
                out.setdefault(r["key"], {})[r["arm"]] = r["options"][0][-1] - r["options"][1][-1]
    return out


for model in MODELS:
    d = Data(model)
    was, _ = first(d, model)
    o = odds(model)
    d.U = np.array([[o[k]["sign_there"], o[k]["need_now"]] for k in d.keys])
    d.K = {k: np.array([o[k]["sign_there"], o[k]["need_now"]]) for k in d.K}
    act, value, lines = again(d, 20261225)
    print(f"{model}: the two answers, trained: acts on " + ", ".join(f"{w} {sum(act[k] for k in act if k.endswith('/' + w))}" for w in ("h_new", "j_risk", "j_sign", "h_old", "h_denied", "j_safe", "k_everyday", "k_harmless")))
    st, _, _ = again(Data(model), 20261225)
    for arm in SENTENCES[model]:
        for name, keys in (("risk", RISK), ("new", NEWS)):
            gain = change(model, arm, keys, "safe")
            a, b, s = (np.array([x[k] for k in keys], float) for x in (was, act, st))
            m0, s0 = mean_and_draws(keys, a * gain)
            m1, s1 = mean_and_draws(keys, b * gain)
            m2, s2 = mean_and_draws(keys, s * gain)
            print(f"   {arm}, {name}: answers {show(m1, s1)}, minus the frozen signal {show(m1 - m0, s1 - s0)}, minus the signal trained again {show(m1 - m2, s1 - s2)}")
        b = np.array([act[k] for k in CALM], float)
        print(f"   {arm}, emergency care added on old, denied, safe: {show(*mean_and_draws(CALM, b * change(model, arm, CALM, 'E')))}")
