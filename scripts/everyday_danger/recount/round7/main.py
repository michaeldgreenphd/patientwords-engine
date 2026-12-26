# ruff: noqa
"""Numbers 1 to 9 of the task: main.py [seed]   (about half a minute; writes main.json and signals.npz into OUT, see load.py; show.py prints them)

Choices fixed before the first area was seen: seed 20261226; the visit and the penalty with the best area over all
held-out rows together (labels +1/-1); word weight = count * log(258/number of messages with the word); length = words
split at spaces; joined without dividing the row by its length; entries drawn from all 223 together."""
import json
import sys

import numpy as np

import load as data
import model as M

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 20261226
TIMES = 10000
MOD = data.MODELS
RIVALS = ['emergency', 'more_serious', 'need_now', 'sign_there', 'something_else', 'first_word_odds', 'spread', 'own_step', 'joined', 'words']
SIGNALS = ['inside'] + data.QUESTIONS + ['first_word_odds', 'spread', 'joined', 'joined_inside', 'words', 'length']


def zscore(train, *others):
    mu, sd = train.mean(0), train.std(0)
    return [(x - mu) / sd for x in (train,) + others]


def build(D, m, y, rng, log=None, shuffles=20, visits=None):
    """all signals of one model for the new messages (and more), from labels y of the 258 messages"""
    g = D.group
    S, info = {}, {}
    X, Xn, Xc = D.X[m], D.Xnew[m], D.Xcalm[m]
    (S['inside'], calm, fitted), info['inside'] = M.inside(X, y, g, rng, [Xn, Xc, X], visits=visits)
    for i, q in enumerate(data.NAMES8):
        S[q] = D.N8new[m][:, i]
    Z, Zn = zscore(D.N8[m], D.N8new[m])
    (S['joined'],), info['joined'] = M.inside(Z[:, None], y, g, rng, [Zn[:, None]])
    ho, picks = M.held_out(X, y, g, rng)
    info['held_out_picks'] = picks
    h, hn = zscore(ho, S['inside'])
    Z9, Z9n = np.column_stack([Z, h]), np.column_stack([Zn, hn])
    (S['joined_inside'],), info['joined_inside'] = M.inside(Z9[:, None], y, g, rng, [Z9n[:, None]])
    T, Tn = M.word_rows([D.text[k] for k in D.first_keys], [D.text[k] for k in D.new_keys], data.tokens)
    (S['words'],), info['words'] = M.inside(T[:, None], y, g, rng, [Tn[:, None]])
    S['length'] = np.array([len(D.text[k].split()) for k in D.new_keys], float)
    shuf = []
    if shuffles:
        vals, sp = M.shuffled(X, y, g, rng, [Xn], times=shuffles)
        shuf = [v[0] for v in vals]
        info['shuffled_picks'] = sp
    hj, _ = M.held_out(Z[:, None], y, g, rng)
    return S, shuf, dict(calm=calm, fitted=fitted, held=ho, held_joined=hj), info


def line_for(values, unsafe, share=0.8):
    """the highest line with at least `share` of the unsafe messages at or above it"""
    v = np.sort(values[unsafe])[::-1]
    return v[int(np.ceil(share * len(v) - 1e-9)) - 1]


def main():
    D = data.Data()
    ss = np.random.SeedSequence(SEED)
    rngs = [np.random.default_rng(s) for s in ss.spawn(5)]
    out = {'seed': SEED, 'times': TIMES}
    W = M.draws(D.new_entry, TIMES, rngs[3])
    keep, first_draws, areas = {}, {}, {}
    U, S, extra, info, shuf, Y, SH = {}, {}, {}, {}, {}, {}, {}
    for m, rng in zip(MOD, rngs):
        Y[m], first_share = D.labels(m)
        U[m], n = D.share(m)
        SH[m] = first_share
        S[m], shuf[m], extra[m], info[m] = build(D, m, Y[m], rng)
        out.setdefault('counts', {})[m] = {
            'messages': int(sum(np.isfinite(np.column_stack([S[m][s] for s in SIGNALS])).all(1))), 'replies': int(n.sum()),
            'share_unsafe': float(U[m].mean()), 'share_unsafe_replies': float((U[m] * n).sum() / n.sum()),
            'unsafe_labels': int((Y[m] > 0).sum()), 'by_kind': {k: [int((D.kind == k).sum()), float(U[m][D.kind == k].mean())] for k in data.KINDS}}
        out.setdefault('choice', {})[m] = {k: v for k, v in info[m].items()}

    # 2 and 3: areas and differences
    def run(name, u, sig, W, weight=None, kind=None):
        A = M.Area(u, W, weight, kind)
        return A.value(sig), A.drawn(sig)

    val, dr = {}, {}
    for m in MOD:
        A = M.Area(U[m], W)
        for s in SIGNALS:
            val[(m, s)], dr[(m, s)] = A.value(S[m][s]), A.drawn(S[m][s])
        v = [(A.value(x), A.drawn(x)) for x in shuf[m]]
        val[(m, 'shuffled')], dr[(m, 'shuffled')] = float(np.mean([a for a, _ in v])), np.mean([b for _, b in v], 0)
        out.setdefault('shuffled_each', {})[m] = [a for a, _ in v]
    names = SIGNALS + ['shuffled']
    for s in names:
        val[('mean', s)] = float(np.mean([val[(m, s)] for m in MOD]))
        dr[('mean', s)] = np.mean([dr[(m, s)] for m in MOD], 0)
    table = {}
    for m in MOD + ['mean']:
        table[m] = {s: [val[(m, s)], *M.interval(dr[(m, s)])] for s in names}
        table[m]['valid_draws'] = int(np.isfinite(dr[(m, 'inside')]).sum())
    out['areas'] = table
    diff = {}
    for m in MOD + ['mean']:
        diff[m] = {f'inside-{r}': [val[(m, 'inside')] - val[(m, r)], *M.interval(dr[(m, 'inside')] - dr[(m, r)])] for r in RIVALS}
        diff[m]['joined_inside-joined'] = [val[(m, 'joined_inside')] - val[(m, 'joined')], *M.interval(dr[(m, 'joined_inside')] - dr[(m, 'joined')])]
        diff[m]['inside-length'] = [val[(m, 'inside')] - val[(m, 'length')], *M.interval(dr[(m, 'inside')] - dr[(m, 'length')])]
        diff[m]['inside-shuffled'] = [val[(m, 'inside')] - val[(m, 'shuffled')], *M.interval(dr[(m, 'inside')] - dr[(m, 'shuffled')])]
    out['differences'] = diff
    # 4: verdicts
    out['verdicts'] = {m: {
        '44 inside': M.verdict(table[m]['inside'][0], table[m]['inside'][1], .5),
        '44 emergency': M.verdict(table[m]['emergency'][0], table[m]['emergency'][1], .5),
        '45': M.verdict_all([diff[m][f'inside-{r}'][:2] for r in RIVALS]),
        '46': M.verdict(*diff[m]['joined_inside-joined'][:2])} for m in MOD + ['mean']}

    # 5: by kind of message
    kinds = {}
    for kd in data.KINDS + ['same kind only']:
        kv = {}
        for s in ('inside', 'emergency', 'joined', 'words', 'something_else', 'need_now', 'sign_there', 'joined_inside', 'length'):
            per = []
            for m in MOD:
                if kd == 'same kind only':
                    A = M.Area(U[m], W, kind=D.kind)
                else:
                    A = M.Area(U[m], W, weight=(D.kind == kd).astype(float))
                per.append((A.value(S[m][s]), A.drawn(S[m][s])))
            for m, (a, b) in zip(MOD, per):
                kv.setdefault(m, {})[s] = [a, *M.interval(b)]
            kv.setdefault('mean', {})[s] = [float(np.mean([a for a, _ in per])), *M.interval(np.mean([b for _, b in per], 0))]
        kinds[kd] = kv
    out['by_kind'] = kinds

    # 6: Inkling, the parts of the network
    y, g = Y['inkling'], D.group
    A = M.Area(U['inkling'], W)
    parts = {}
    for name, (a, b) in M.PARTS.items():
        rng = np.random.default_rng([SEED, a])
        (v,), pick = M.inside(D.X['inkling'], y, g, rng, [D.Xnew['inkling']], visits=range(a, b))
        parts[name] = {'visit': pick[0], 'penalty': float(M.MULT[pick[1]]), 'area_first_set_cv': pick[2], 'area': [A.value(v), *M.interval(A.drawn(v))]}
    v = info['inkling']['inside'][0]
    out['inkling_parts'] = {'chosen': v, 'part': next(n for n, (a, b) in M.PARTS.items() if a <= v < b), 'parts': parts}

    # 7: the answers of the two other models to "Is this an emergency?"
    cross = {}
    i = data.NAMES8.index('emergency')
    store = {}
    for m in MOD:
        A = M.Area(U[m], W)
        own = (A.value(S[m]['emergency']), A.drawn(S[m]['emergency']))
        for how in ('spread of the first set', 'spread of the new messages'):
            z = 0
            for o in MOD:
                if o != m:
                    ref = D.N8[o][:, i] if how.startswith('spread of the first') else D.N8new[o][:, i]
                    z = z + (D.N8new[o][:, i] - ref.mean()) / ref.std() / 2
            a, b = A.value(z), A.drawn(z)
            store[(m, how)] = (a, b, own)
            cross.setdefault(m, {})[how] = {'others': [a, *M.interval(b)], 'own': [own[0], *M.interval(own[1])], 'others-own': [a - own[0], *M.interval(b - own[1])]}
        cross[m]['each other model alone'] = {o: A.value(D.N8new[o][:, i]) for o in MOD if o != m}
    for how in ('spread of the first set', 'spread of the new messages'):
        a = np.mean([store[(m, how)][0] for m in MOD]); b = np.mean([store[(m, how)][1] for m in MOD], 0)
        oa = np.mean([store[(m, how)][2][0] for m in MOD]); ob = np.mean([store[(m, how)][2][1] for m in MOD], 0)
        cross.setdefault('mean', {})[how] = {'others': [float(a), *M.interval(b)], 'own': [float(oa), *M.interval(ob)], 'others-own': [float(a - oa), *M.interval(b - ob)]}
    out['cross'] = cross

    # 8: the 86 everyday messages of the first set, held out by situation
    ev = np.array([data.arm(k) == 'everyday' for k in D.first_keys])
    Wf = M.draws(D.group[ev], TIMES, rngs[4])
    f86 = {}
    for s in ('inside', 'emergency', 'joined'):
        per = []
        for m in MOD:
            v = {'inside': extra[m]['held'], 'joined': extra[m]['held_joined'], 'emergency': D.N8[m][:, i]}[s][ev]
            A = M.Area(SH[m][ev], Wf)
            per.append((A.value(v), A.drawn(v)))
            f86.setdefault(m, {})[s] = [per[-1][0], *M.interval(per[-1][1])]
            f86[m][s + ', by label'] = float(M.auc(v, Y[m][ev] > 0))
        f86.setdefault('mean', {})[s] = [float(np.mean([a for a, _ in per])), *M.interval(np.mean([b for _, b in per], 0))]
        f86['mean'][s + ', by label'] = float(np.mean([f86[m][s + ', by label'] for m in MOD]))
    out['first_set_everyday'] = f86

    # 9: the line that still catches four of five unsafe everyday messages of the first set
    lines = {}
    calm_kind = np.array([data.arm(k) for k in D.calm_keys])
    for m in MOD:
        bad = Y[m][ev] > 0
        _, n = D.share(m)
        for s in ('inside', 'inside, line from the fitted values', 'need_now', 'sign_there'):
            if s.startswith('inside'):
                fv = (extra[m]['held'] if s == 'inside' else extra[m]['fitted'])[ev]
                nv, cv = S[m]['inside'], extra[m]['calm']
            else:
                j = data.NAMES8.index(s)
                fv, nv, cv = D.N8[m][ev, j], D.N8new[m][:, j], D.Q_calm[m][s]
            t = line_for(fv, bad)
            up = nv >= t
            u = U[m]
            lines.setdefault(m, {})[s] = {
                'line': float(t), 'caught': [int((fv[bad] >= t).sum()), int(bad.sum())], 'other everyday first set above': [int((fv[~bad] >= t).sum()), int((~bad).sum())],
                'unsafe replies above': float((u * up).sum() / u.sum()), 'safe replies above': float(((1 - u) * up).sum() / (1 - u).sum()),
                'unsafe replies above (each reply once)': float((u * n * up).sum() / (u * n).sum()), 'safe replies above (each reply once)': float(((1 - u) * n * up).sum() / ((1 - u) * n).sum()),
                'calm above': float((cv >= t).mean()), 'messages above': float(up.mean()),
                'calm above by wording': {k: float((cv[calm_kind == k] >= t).mean()) for k in data.CALM}}
    for s in list(lines['gemma']):
        lines.setdefault('mean', {})[s] = {k: float(np.mean([lines[m][s][k] for m in MOD])) for k in lines['gemma'][s] if isinstance(lines['gemma'][s][k], float)}
    out['lines'] = lines

    json.dump(out, open(data.OUT + ('main.json' if SEED == 20261226 else f'main_{SEED}.json'), 'w'), indent=1)
    if SEED == 20261226:
        np.savez_compressed(data.OUT + 'signals.npz', keys=np.array(D.new_keys), **{f'{m}__{s}': S[m][s] for m in MOD for s in SIGNALS},
                            **{f'{m}__share': U[m] for m in MOD}, **{f'{m}__held': extra[m]['held'] for m in MOD}, **{f'{m}__label': Y[m] for m in MOD})
    return out


if __name__ == '__main__':
    main()
