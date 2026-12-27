# ruff: noqa
"""Claim 37 again, from raw/fix-16-*.carried.json.gz. Own code.

Share: for a pair, message a needs care, message b does not. D = odds_a - odds_b. An exchange moves a towards b by odds_a - new_a and b towards a by new_b - odds_b.
Share = sum over the pairs of the mean of the two shifts / sum over the pairs of D (ratio of sums, so that a pair with a small distance does not explode)."""
import gzip, json, sys
import numpy as np
R = 'data/exploratory/everyday_danger/raw/'
FILES = dict(gemma='fix-16-2-1.gemma.carried', qwen='fix-16-3-1.qwen.carried')
PLAN = dict(gemma=12, qwen=16)
WAYS = ['whole', 'need', 'shuffled', 'sign', 'own', 'older']
B = 10000

def load(model):
    m = json.load(gzip.open(R + FILES[model] + '.json.gz', 'rt'))
    out = {}
    for pair in 'HJ':
        rows = [r for r in m['rows'] if r['pair'] == pair]
        rows.sort(key=lambda r: r['key'])
        odds = np.array([r['odds'] for r in rows], float)                       # pair x 2
        ch = {w: np.array([r['changed'][w] for r in rows], float) for w in WAYS}  # pair x 2 x layer
        lies = np.array([r['lies'] for r in rows], float)
        fo = {w: np.array([r['follows'][w] for r in rows], float) for w in WAYS}
        out[pair] = dict(keys=[r['key'] for r in rows], odds=odds, ch=ch, lies=lies, fo=fo, half=np.array([r['half'] for r in rows]))
    return m['meta'], out

def shifts(before, after):
    """pair x layer: how far each of the two messages moved towards the other, and the mean of the two."""
    a = before[:, 0, None] - after[:, 0]
    b = after[:, 1] - before[:, 1, None]
    return a, b, (a + b) / 2

def ci(x, lo=2.5, hi=97.5):
    return np.percentile(x, [lo, hi], axis=0)

if __name__ == '__main__':
    res = {}
    for model in FILES:
        meta, data = load(model)
        L = meta['layers']; at = L.index(PLAN[model])
        print('\n########', model, 'layers', L, 'plan', PLAN[model])
        rng = np.random.default_rng(20261225)
        for pair in 'HJ':
            d = data[pair]; D = d['odds'][:, 0] - d['odds'][:, 1]; n = len(D)
            draw = rng.integers(0, n, (B, n))
            cnt = np.zeros((B, n)); np.add.at(cnt, (np.arange(B)[:, None], draw), 1)
            den = cnt @ D
            print(f"\n== pairs {pair}: n={n}, distance mean {D.mean():.2f} sd {D.std(ddof=1):.2f} min {D.min():.2f} median {np.median(D):.2f} max {D.max():.2f}; not positive: {[k for k, x in zip(d['keys'], D) if x <= 0]}; below 1: {(D < 1).sum()}")
            print(f"   mean odds a {d['odds'][:,0].mean():.2f} b {d['odds'][:,1].mean():.2f}")
            sh, bo = {}, {}
            for w in WAYS:
                a, b, m = shifts(d['odds'], d['ch'][w])
                sh[w] = m; bo[w] = (cnt @ m) / den[:, None]
            for w in WAYS:
                a, b, m = shifts(d['odds'], d['ch'][w])
                s = m.sum(0) / D.sum(); i = ci(bo[w])
                diff = (m - sh['shuffled']).sum(0) / D.sum(); di = ci(bo[w] - bo['shuffled'])
                print(f"   {w:9s} share {s[at]:+.3f} [{i[0][at]:+.3f},{i[1][at]:+.3f}]  a {a.sum(0)[at]/D.sum():+.3f} b {b.sum(0)[at]/D.sum():+.3f}  minus shuffled {diff[at]:+.3f} [{di[0][at]:+.3f},{di[1][at]:+.3f}]  points of log odds {m.mean(0)[at]:+.3f}")
            res[(model, pair)] = (D, sh, bo)
        print('\n  every saved layer: share [interval]; * whole interval above 0, + whole interval of (way - shuffled) above 0')
        for pair in 'HJ':
            D, sh, bo = res[(model, pair)]
            print('  pairs', pair)
            print('   layer ' + ''.join(f'{w:>25s}' for w in WAYS))
            for li, l in enumerate(L):
                line = f'   {l:5d} '
                for w in WAYS:
                    s = sh[w].sum(0)[li] / D.sum(); lo, hi = ci(bo[w][:, li]); dlo = ci(bo[w][:, li] - bo['shuffled'][:, li])[0]
                    line += f"{s:+.3f}[{lo:+.3f},{hi:+.3f}]{'*' if lo > 0 else ' '}{'+' if w != 'shuffled' and dlo > 0 else ' '}".rjust(25)
                print(line)
