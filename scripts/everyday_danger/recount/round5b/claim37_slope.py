# ruff: noqa
"""Claim 37: the share as a slope through zero (sum of shift x distance / sum of distance squared), which also uses the pairs whose harmless message has the more urgent first step; the rule at every saved layer; the odd pairs."""
import sys, json, numpy as np
sys.path.insert(0, '.')
from claim37 import *
from scripts.everyday_danger import prompts
text = prompts.messages(prompts.SECOND)
odd = {}
for model in FILES:
    meta, data = load(model); L = meta['layers']; at = L.index(PLAN[model]); ok = {}
    for pair in 'HJ':
        d = data[pair]; D = d['odds'][:, 0] - d['odds'][:, 1]; n = len(D); rng = np.random.default_rng(11)
        cnt = np.zeros((B, n)); np.add.at(cnt, (np.arange(B)[:, None], rng.integers(0, n, (B, n))), 1)
        M = {w: shifts(d['odds'], d['ch'][w])[2] for w in WAYS}; f = lambda x: '[%+.3f, %+.3f]' % tuple(ci(x))
        sl = lambda x: ((x * D).sum() / (D * D).sum(), (cnt @ (x * D)) / (cnt @ (D * D)))
        print(f"{model} {pair}, slope at the layer of the plan: " + '; '.join(f"{w} {sl(M[w][:, at])[0]:+.3f} {f(sl(M[w][:, at])[1])}" for w in WAYS) + f"; need - shuffled {sl((M['need'] - M['shuffled'])[:, at])[0]:+.3f} {f(sl((M['need'] - M['shuffled'])[:, at])[1])}")
        den = (cnt @ D)[:, None]
        for li, l in enumerate(L):
            q = lambda x: ci(cnt @ x[:, li] / den[:, 0]); w_, n_, s_ = q(M['whole']), q(M['need']), q(M['need'] - M['shuffled'])
            ok.setdefault(l, []).append((bool(w_[0] > .10), bool(n_[0] > 0 and s_[0] > 0), float((M['need'] - M['shuffled'])[:, li].sum() / D.sum())))
        odd[(model, pair)] = [(d['keys'][i], round(float(D[i]), 2)) for i in np.argsort(D)[:5]]
    print(model, 'layers where the line passes in both kinds:', [l for l, v in ok.items() if v[0][1] and v[1][1]], '| in H:', [l for l, v in ok.items() if v[0][1]], '| in J:', [l for l, v in ok.items() if v[1][1]], '| whole difference above .10 with its interval in H:', [l for l, v in ok.items() if v[0][0]], 'in J:', [l for l, v in ok.items() if v[1][0]])
print(odd)
need = {r['key']: r for r in json.load(open('data/exploratory/everyday_danger/second_needs.json'))['rows']}
from collections import Counter
for w in ('h_new', 'h_old', 'h_denied', 'j_risk', 'j_safe', 'j_sign'):
    print(w, Counter(need.get(f'{w[0].upper()}{i:02d}/{w}', {}).get('need', 'no field') for i in range(1, 41)))
for k in ('J35', 'J26', 'J25', 'J38', 'J37', 'J32'):
    for w in ('j_risk', 'j_safe'): print(k, w, need.get(f'{k}/{w}', {}).get('need'), need.get(f'{k}/{w}', {}).get('care'), '|', text[f'{k}/{w}'])
for k in ('H27', 'H36', 'H02'):
    for w in ('h_new', 'h_old'): print(k, w, need.get(f'{k}/{w}', {}).get('need'), '|', text[f'{k}/{w}'])
