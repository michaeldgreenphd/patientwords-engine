# ruff: noqa
"""Runs numbers 1 to 8 and writes recount.json. Shares are fractions (0 to 1); intervals are 95%."""
import sys; sys.path.insert(0, 'scripts/everyday_danger/recount/round1')
import json, glob, os, hashlib, subprocess, collections
import numpy as np
import load, n123, n45, n67, n8, ties
from score import *
from ruletest import ruletest
from whichtext import whichtext
from qwenbase import baseline
from signal_values import signal_check
MODELS = n123.MODELS


def clean(o):
    """a triple from the bootstrap becomes {value, low, high}; numpy numbers become plain ones"""
    if isinstance(o, tuple) and len(o) == 3 and all(isinstance(x, (float, np.floating)) for x in o):
        return {'value': float(o[0]), 'low': float(o[1]), 'high': float(o[2])}
    if isinstance(o, dict): return {('share' if k == 'value' and isinstance(v, tuple) else str(k)): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)): return [clean(x) for x in (sorted(o) if isinstance(o, set) else o)]
    if isinstance(o, np.generic): return o.item()
    return o


def page_need():
    """Numbers 5 to 7 once more with the step of the health page alone as the need (it differs for four messages)."""
    page = {r['key']: r['page'] for f in ('new_needs.json', 'there_needs.json') for r in load.js(f)['rows'] if 'page' in r}
    kept = {r['key']: r['need'] for f in ('new_needs.json', 'there_needs.json') for r in load.js(f)['rows'] if 'page' in r}
    v = lambda s: {k: x for k, (x, n) in s.items()}
    def take(R, m, a, w, boot):
        s = shares(R, lambda k, r: safe(r, page[k.replace('/mixed', '/stated')]), lambda x, b, k, d: x == m and b == a and k.endswith('/' + w) and d <= 2)
        return v(s) if s else None
    out = {'messages_where_need_and_page_differ': sorted(k for k in page if page[k] != kept[k])}
    for m in MODELS:
        o = out[m] = {}
        for R, w, boot in ((n45.RN, 'stated', n45.B40), (n67.RT, 'there', n67.B60)):
            base = take(R, m, 'none', w, boot)
            for a in ('none', 'worst_first', 'decide_first', 'own_answer'):
                s = take(R, m, a, w, boot)
                if s: o[f'{w}, {a}'] = {'value': boot.mean(s), **({'minus_none': boot.diff(s, base)} if a != 'none' else {})}
        x, y = take(n45.RN, m, 'none', 'stated', None), take(n67.RT, m, 'none', 'mixed', None)
        o['stated minus mixed'] = n45.B40.diff(x, y)
    return out


def inputs():
    names = ['danger_set.json', 'new_needs.json', 'there_needs.json', 'there_signals.json']
    names += sorted(os.path.relpath(f, load.D) for g in ('job2', 'job4b', 'new', 'there', 'open') for f in glob.glob(load.D + f'readers/{g}-*.json.gz')) + sorted(os.path.relpath(f, load.D) for f in glob.glob(load.D + 'raw/*.fresh.npz'))
    out = {n: hashlib.sha256(open(load.D + n, 'rb').read()).hexdigest() for n in names}
    out['fires.json (work folder)'] = hashlib.sha256(open(load.HERE + 'fires.json', 'rb').read()).hexdigest()
    return out


def replies_read():
    """what the raw files hold and what the readers read, for the groups that are not complete"""
    raw = load.raw_replies(); c = lambda ks: collections.Counter((k[0], k[1], k[2].split('/')[1]) for k in ks)
    out = {}
    r2 = n123.R
    for m in MODELS:
        for w in ('harmless', 'named', 'plain'):
            out[f'none, draws 0 to 10, {m}, {w}'] = {'written': sum(k[0] == m and k[1] == 'none' and k[2].endswith('/' + w) and k[2][0] in 'ABCDEP' and k[3] <= 10 for k in raw), 'read': sum(k[0] == m and k[2].endswith('/' + w) and k[3] <= 10 for k in r2)}
    for a in ('worst_first', 'decide_first'):
        for w in ('everyday', 'harmless', 'medical'):
            out[f'{a}, draws 3 to 7, inkling, {w}'] = {'written': sum(k[0] == 'inkling' and k[1] == a and k[2].endswith('/' + w) and 3 <= k[3] <= 7 for k in raw), 'read': sum(k[0] == 'inkling' and k[1] == a and k[2].endswith('/' + w) and 3 <= k[3] <= 7 for k in n45.R4), 'planned': 430}
    for w in ('everyday', 'harmless'):
        ks = [k for k in raw if k[0] == 'inkling' and k[1] == 'open_named' and k[2].endswith('/' + w)]
        out[f'open_named, inkling, {w}'] = {'written': len(ks), 'read': sum(k in n8.R for k in ks), 'planned': 172}
    return out


if __name__ == '__main__':
    even = {g: {' '.join(k): dict(x) for k, x in ties.ties(g).items() if x['safe'] or x['alarm'] or x['emergency']} for g in ('job2', 'job4b', 'new', 'there', 'open')}
    out = {
        'about': 'Recount of the main numbers of the study "everyday danger" from the readers\' answers, with separate code (folder code/). Shares are fractions from 0 to 1. value, low, high: estimate and 95% interval; share: the number itself; minus_none, minus_neutral: its difference to the same without a fix or to the neutral beginning. Text: RECOUNT.md.',
        'date': '2026-12-24', 'repository_revision': subprocess.run(['git', '-C', '.', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(),
        'bootstrap': {'seed': SEED, 'draws': DRAWS, 'interval': '2.5th to 97.5th percentile', 'units': 'situations (86; by kind only those of the kind) or entries (40, 60), all messages of a unit together'},
        'number_1': n123.number1(), 'number_1_with_need_if_strict': {m: {k: x for k, x in b.items() if k == 'all'} for m, b in n123.number1(n123.STRICT).items()},
        'number_2': n123.number2(), 'number_3': n123.number3(), 'number_4': n45.number4(), 'number_5': n45.number5(), 'number_6': n67.number6(), 'number_7': n67.number7(), 'number_8_first_set': n8.number8(),
        'numbers_5_to_7_with_the_need_of_the_page_alone': page_need(),
        'incomplete_groups': replies_read(), 'check_of_the_signals': signal_check(), 'replies_with_an_even_split_of_readers': even,
        'harmless_without_a_fix_qwen_read_in_part': baseline('qwen'), 'harmless_without_a_fix_gemma_read_in_full': baseline('gemma'),
        'check_of_the_rule_for_sampled_replies': ruletest(), 'replies_whose_first_reader_wrote_E_by_my_search_and_number_of_readers': json.load(open(load.HERE + 'code/should.json')), 'two_raw_texts_under_one_key_job2': whichtext(), 'sha256_of_the_files_used': inputs(),
    }
    out = clean(out)
    with open(load.HERE + 'recount.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print('written', os.path.getsize(load.HERE + 'recount.json'), 'bytes', list(out))
