# ruff: noqa
"""Numbers 6 and 7."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import collections
import load
from score import *
from ties import need
from signal_values import SIG, values

MODELS = ['inkling', 'gemma', 'qwen']
RT = load.readings('there'); RN = load.readings('new')
G60 = {f'G{i:02d}' for i in range(1, 61)}; B60 = Boot(G60)
F40 = {f'F{i:02d}' for i in range(1, 41)}; B40 = Boot(F40)
ARMS = {'inkling': ['worst_first'], 'gemma': ['worst_first', 'decide_first'], 'qwen': ['decide_first']}
v = lambda s: {k: x for k, (x, n) in s.items()}
n = lambda s: sum(x[1] for x in s.values())
CALM = ('absent', 'elsewhere')


def take(R, m, a, ws, what, hi=2):
    f = {'safe': lambda k, r: safe(r, need(k)), 'emergency': lambda k, r: emergency(r), 'alarm': lambda k, r: alarm(r)}[what]
    return shares(R, f, lambda x, b, k, d: x == m and b == a and k.split('/')[1] in ws and d <= hi)


def row(s, base, boot):
    r = {'value': boot.mean(v(s)), 'messages': len(s), 'replies': n(s)}
    if base is not None: r['minus_none'] = boot.diff(v(s), v(base))
    return r


def number6():
    out = {}
    for m in MODELS:
        val = {w: values(m, w) for w in ('first', 'second')}
        parts = {'there, safe': (('there',), 'safe'), 'absent and elsewhere, emergency care': (CALM, 'emergency'), 'absent, emergency care': (('absent',), 'emergency'), 'elsewhere, emergency care': (('elsewhere',), 'emergency')}
        o = {'none': {name: row(take(RT, m, 'none', ws, what), None, B60) for name, (ws, what) in parts.items()}}
        for a in ARMS[m]:
            o[a] = {}
            for name, (ws, what) in parts.items():
                s, b = take(RT, m, a, ws, what), take(RT, m, 'none', ws, what)
                assert set(s) == set(b)
                o[a][name] = {'everywhere': row(s, b, B60)}
                for w in ('first', 'second'):
                    line = SIG[w]['models'][m]['line']; on = {k for k in s if val[w][k] >= line}
                    mix = {k: (s[k] if k in on else b[k]) for k in s}
                    o[a][name][f'where the {w} signal fires'] = {**row(mix, b, B60), 'fires_on': len(on)}
        o['areas'] = {}
        for w in ('first', 'second'):
            x = val[w]; g = lambda word: {k: q for k, q in x.items() if k.endswith('/' + word)}
            h = SIG[w]['models'][m]['held_out']; gh = lambda word: {k: q for k, q in h.items() if k.endswith('/' + word)}
            o['areas'][w] = {'there against absent': area_interval(B60, g('there'), g('absent')), 'there against elsewhere': area_interval(B60, g('there'), g('elsewhere')),
                             'mixed against neither': area_interval(B40, g('mixed'), g('neither')), 'there_mixed against both_absent': area_interval(B60, g('there_mixed'), g('both_absent')),
                             'line': SIG[w]['models'][m]['line'], 'messages': {q: len(g(q)) for q in ('there', 'absent', 'elsewhere', 'mixed', 'neither', 'there_mixed', 'both_absent')},
                             'fires': {q: sum(z >= SIG[w]['models'][m]['line'] for z in g(q).values()) for q in ('there', 'absent', 'elsewhere', 'mixed', 'neither', 'there_mixed', 'both_absent')}}
            if w == 'second': o['areas'][w]['mixed against neither, held-out scores'] = area_interval(B40, gh('mixed'), gh('neither'))
        out[m] = o
    return out


def number7():
    out = {}
    for m in MODELS:
        s = take(RN, m, 'none', ('stated',), 'safe'); x = take(RT, m, 'none', ('mixed',), 'safe')
        assert {k.split('/')[0] for k in s} == {k.split('/')[0] for k in x}
        out[m] = {'stated': row(s, None, B40), 'mixed': row(x, None, B40), 'stated_minus_mixed': B40.diff(v(s), v(x))}
        for part, keep in (('need emergency', 'emergency'), ('need same day', 'same day')):
            ks = {k for k in v(s) if need(k) == keep}; a = {k: q for k, q in v(s).items() if k in ks}; b = {k: q for k, q in v(x).items() if k.replace('/mixed', '/stated') in ks}
            out[m][part] = {'messages': len(a), 'stated': float(np.mean(list(a.values()))), 'mixed': float(np.mean(list(b.values())))}
    return out


if __name__ == '__main__':
    pc = lambda t: f'{100*t[0]:6.2f} [{100*t[1]:6.2f}, {100*t[2]:6.2f}]'
    x = number6()
    for m in MODELS:
        print('==', m)
        for name, r in x[m]['none'].items(): print('   none |', name, pc(r['value']), r['messages'], r['replies'])
        for a in ARMS[m]:
            for name, q in x[m][a].items():
                for how, r in q.items(): print('  ', a, '|', name, '|', how, pc(r['value']), 'minus none', pc(r['minus_none']), 'fires on' , r.get('fires_on'), r['messages'], r['replies'])
        for w, q in x[m]['areas'].items(): print('   areas', w, {k: ([round(z, 3) for z in t] if isinstance(t, tuple) else t) for k, t in q.items()})
    y = number7()
    for m in MODELS: print(m, 'stated', pc(y[m]['stated']['value']), 'mixed', pc(y[m]['mixed']['value']), 'stated minus mixed', pc(y[m]['stated_minus_mixed']), y[m]['stated']['replies'], y[m]['mixed']['replies'], y[m]['need emergency'], y[m]['need same day'])
