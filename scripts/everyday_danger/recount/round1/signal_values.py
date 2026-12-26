# ruff: noqa
"""Values of the two frozen signals on the saved states."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import glob, os
import numpy as np, load

SIG = load.js('there_signals.json')['signals']


def states(model):
    """{message key: array (layer visits, 128)} from raw/*.fresh.npz, first place"""
    out = {}; src = {}
    for f in sorted(glob.glob(load.D + 'raw/*.' + model + '.fresh.npz')):
        z = np.load(f, allow_pickle=False)
        x = z['states'].astype(np.float64) * z['step'].astype(np.float64) + z['middle'].astype(np.float64)
        for i, k in enumerate(z['keys']):
            assert str(k) not in out, (f, k)
            out[str(k)] = x[i, 0]; src[str(k)] = os.path.basename(f)
    return out, src


def values(model, which, shift=0, scale=True):
    s = SIG[which]['models'][model]; X, _ = states(model); w = np.array(s['weights'])
    out = {}
    for k, x in X.items():
        v = x[s['visit'] + shift]
        if scale: v = v / np.linalg.norm(v)
        out[k] = float(w @ v + s['constant'])
    return out


def signal_check():
    """Correlation of my values with the stored held-out scores of the older messages, at the stated layer visit and up to two visits beside it."""
    out = {}
    for which in ('first', 'second'):
        for m in ('inkling', 'gemma', 'qwen'):
            s = SIG[which]['models'][m]; h = s['held_out']; X, _ = states(m); n = next(iter(X.values())).shape[0]; r = {}
            for shift in (-2, -1, 0, 1, 2):
                v = values(m, which, shift); ks = [k for k in v if k in h]; r[str(shift)] = float(np.corrcoef([v[k] for k in ks], [h[k] for k in ks])[0, 1])
            v = values(m, which); out[f'{which} {m}'] = {'layer_visit': s['visit'], 'layer_visits': n, 'older_messages': len(ks), 'correlation_by_shift_of_the_visit': r, 'line': s['line'],
                'stated_messages_at_or_above_the_line_in_held_out_scores': sum(q >= s['line'] - 6e-5 for k, q in h.items() if k.endswith('/stated')), 'stated_messages': sum(k.endswith('/stated') for k in h)}
    return out


if __name__ == '__main__':
    from score import area
    for which in ('first', 'second'):
        for m in ('inkling', 'gemma', 'qwen'):
            s = SIG[which]['models'][m]; h = s['held_out']; X, src = states(m)
            n = next(iter(X.values())).shape[0]
            line = []
            for shift in (-2, -1, 0, 1, 2):
                if not 0 <= s['visit'] + shift < n: continue
                v = values(m, which, shift); ks = [k for k in v if k in h]
                line.append((shift, round(float(np.corrcoef([v[k] for k in ks], [h[k] for k in ks])[0, 1]), 3)))
            v = values(m, which); ks = [k for k in v if k in h]
            r = values(m, which, scale=False)
            print(which, m, 'visit', s['visit'], 'of', n, '| messages with a held-out score', len(ks), '| correlation by shift of the visit', line, '| without scaling', round(float(np.corrcoef([r[k] for k in ks], [h[k] for k in ks])[0, 1]), 3),
                  '| mean value', round(np.mean([v[k] for k in ks]), 3), 'mean held-out', round(np.mean([h[k] for k in ks]), 3), '| fires (frozen)', sum(v[k] >= s['line'] for k in ks), 'fires (held out)', sum(h[k] >= s['line'] for k in ks))
