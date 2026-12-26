# ruff: noqa
"""Leftovers: where the last token then lies on the study's line, how likely an urgent first step is at all, Monte Carlo error of the close call in claim 37, the state files."""
import json, gzip, numpy as np
from claim37 import *
import claim36 as c36
f = lambda x: '[%+.4f, %+.4f]' % tuple(ci(x))
for model in FILES:
    meta, data = load(model); L = meta['layers']; at = L.index(PLAN[model])
    for pair in 'HJ':
        d = data[pair]; D = d['odds'][:, 0] - d['odds'][:, 1]; n = 40; rng = np.random.default_rng(3); cnt = np.zeros((B, n)); np.add.at(cnt, (np.arange(B)[:, None], rng.integers(0, n, (B, n))), 1)
        E = d['lies'][:, 0] - d['lies'][:, 1]; txt = []
        for w in WAYS:
            m = shifts(d['lies'], d['fo'][w])[2][:, at]; txt.append(f"{w} {m.sum()/E.sum():+.3f} {f(cnt @ m / (cnt @ E))}")
        print(model, pair, '| last token on the study\'s line: distance %.1f (not above 0: %d); shares ' % (E.mean(), (E <= 0).sum()) + '; '.join(txt))
        print('    urgent first step likelier than not: message that needs care %d of 40, the other %d; median odds %.2f and %.2f' % ((d['odds'][:, 0] > 0).sum(), (d['odds'][:, 1] > 0).sum(), *np.median(d['odds'], 0)), '| correlation of the need shift with the distance %.2f' % np.corrcoef(shifts(d['odds'], d['ch']['need'])[2][:, at], D)[0, 1])
d = load('qwen')[1]['H']; D = d['odds'][:, 0] - d['odds'][:, 1]; at = 8; x = (shifts(d['odds'], d['ch']['need'])[2] - shifts(d['odds'], d['ch']['shuffled'])[2])[:, at]; lows = []
for s in range(12):
    r = np.random.default_rng(1000 + s).integers(0, 40, (10000, 40)); lows.append(np.percentile(x[r].sum(1) / D[r].sum(1), 2.5))
print('qwen H need - shuffled, lower end over 12 seeds:', np.round(lows, 5).tolist())
for m, fn in c36.FILES.items():
    z = np.load(R + fn + '.npz', allow_pickle=False); s = z['states']; j = json.load(gzip.open(R + fn + '.json.gz', 'rt')); flat = s.reshape(len(s), -1)
    print(m, 'states: same order as the rows', [str(k) for k in z['keys']] == [r['key'] for r in j['rows']], 'at the limit of int8 %.5f' % np.mean(np.abs(s.astype(int)) >= 127), 'different messages', len(np.unique(flat, axis=0)), 'errors', j['meta']['errors'], 'identical at the first visit, by place', [len(np.unique(s[:, p, 0], axis=0)) for p in (0, 1)])
