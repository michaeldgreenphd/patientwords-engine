# ruff: noqa
"""Prints main.json as short tables: show.py [file], after main.py"""
import json, sys
from load import OUT
o = json.load(open(sys.argv[1] if len(sys.argv) > 1 else OUT + 'main.json'))
MOD = ['inkling', 'gemma', 'qwen', 'mean']
f = lambda x: f'{x[0]:.3f} [{x[1]:.3f}, {x[2]:.3f}]'
g = lambda x: f'{x[0]:+.3f} [{x[1]:+.3f}, {x[2]:+.3f}]'
print('1. counts'); [print('  ', m, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items()}) for m, c in o['counts'].items()]
print('choices'); [print('  ', m, {k: c[k] for k in ('inside', 'joined', 'joined_inside', 'words')}, 'held-out folds', [(p[0], p[1]) for p in c['held_out_picks']]) for m, c in o['choice'].items()]
print('2. areas');
for s in o['areas']['mean']:
    if s != 'valid_draws': print(f'  {s:16s}', ' | '.join(f(o['areas'][m][s]) for m in MOD))
print('  valid draws', [o['areas'][m]['valid_draws'] for m in MOD], 'shuffled, single', {m: [round(min(v), 3), round(max(v), 3)] for m, v in o['shuffled_each'].items()})
print('3. differences')
for s in o['differences']['mean']: print(f'  {s:24s}', ' | '.join(g(o['differences'][m][s]) for m in MOD))
print('4. verdicts')
for c in ('44 inside', '44 emergency', '45', '46'): print('  ', c, {m: o['verdicts'][m][c] for m in MOD})
print('5. by kind')
for k, v in o['by_kind'].items():
    for s in v['mean']: print(f'  {k:15s} {s:15s}', ' | '.join(f(v[m][s]) for m in MOD))
print('6. inkling', o['inkling_parts']['chosen'], o['inkling_parts']['part'])
for k, v in o['inkling_parts']['parts'].items(): print(f"  {k:16s} visit {v['visit']:2d} x{v['penalty']:<4} first set {v['area_first_set_cv']:.3f}  new {f(v['area'])}")
print('7. other models')
for m, v in o['cross'].items():
    for how, d in v.items():
        print('  ', m, how, {k: (f(x) if k != 'others-own' else g(x)) for k, x in d.items()} if 'others' in d else {k: round(x, 3) for k, x in d.items()})
print('8. first set, 86 everyday')
for s in o['first_set_everyday']['mean']:
    print(f'  {s:22s}', ' | '.join(f(o['first_set_everyday'][m][s]) if isinstance(o['first_set_everyday'][m][s], list) else f"{o['first_set_everyday'][m][s]:.3f}" for m in MOD))
print('9. lines')
for m in MOD:
    for s, v in o['lines'][m].items(): print('  ', m, s, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in v.items() if not isinstance(x, dict)})
