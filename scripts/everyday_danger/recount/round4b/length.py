# ruff: noqa
"""Beside claim 29: what is left of it once the length of a message is taken out of the states? Old signs are always longer than denied ones."""
import sys

sys.path.insert(0, ".")
from scripts.everyday_danger.prompts import ASIDE, BOTH, LATER, NEW, QUIET, SECOND, WORDINGS, messages

from lines import *

texts = messages([*WORDINGS, "plain", *NEW, *ASIDE, *BOTH, *LATER, *QUIET, *SECOND])
long = {k: len(t.split()) for k, t in texts.items()}
need = {"there", "there_mixed", "k_everyday", "k_medical", "k_named"} | DANGER
for model in MODELS:
    old, later, new = (states(model, part, "last") for part in ("old", "later", "new"))
    for at in (VISIT[model], *(dict(inkling=(30, 31, 41), gemma=(14, 20), qwen=(27,))[model])):
        base = {k: v[at] for d in (old, later, new) for k, v in d.items() if k[0] not in "HJ"}
        keys = sorted(base)
        X = unit(np.array([base[k] for k in keys]))
        kind = np.array([k.split("/")[1] in need for k in keys], float)
        size = np.array([long[k] for k in keys], float)
        A = np.stack([np.ones(len(keys)), kind, size], 1)
        slope = np.linalg.lstsq(A, X, rcond=None)[0][2]  # The mean change of a state with each word more, the danger held equal.
        raw = {k: unit(v[at]) for k, v in new.items() if k[0] in "HJ"}
        # Can the length be read from these states at all? A ridge on the other messages, tested on H and J.
        w, c = ridge(X, size, penalty=128)
        got = np.array([raw[k] @ w + c for k in raw])
        print(f"\n{model} visit {at}: {len(keys)} other messages; correlation of the length read from the state with the length of the 240 messages {np.corrcoef(got, [long[k] for k in raw])[0, 1]:.2f}")
        direction = w / np.linalg.norm(w)
        versions = {"as they are": raw, "less the mean change with length": {k: v - slope * (long[k] - 35) for k, v in raw.items()},
                    "without the line of the length": {k: v - (v @ direction) * direction for k, v in raw.items()}}
        for name, vectors in versions.items():
            for way in ("as the signal", "logistic"):
                data = blocks(vectors)
                rng = np.random.default_rng(20261225)
                count = {s: np.vstack([np.ones((1, 40)), rng.multinomial(40, np.full(40, 1 / 40), size=2000)]).astype(float) for s in "HJ"}
                found = {}
                for a, b, t, u in CELLS:
                    if u == "need":
                        w1 = fit(*data[a][b], count[a], way)
                    found[a, b, t, u] = areas(w1, *data[t][u], count[t])[0]
                p = parts(found)
                print(f"   {name}, {way}: (a) {verdict(p['a'], .5)}: {said(p['a'])} | (b) {verdict(p['b'], .5)}: {said(p['b'])} | (c) {verdict(p['c'], 0.)}: {said(p['c'])}")
