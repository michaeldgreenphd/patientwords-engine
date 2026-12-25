# ruff: noqa
"""The plan quotes 5.4 (worst_sign), -0.1 (worst_need), -10.6 (worst_out) and 6.4 (sign_there): gain in safe replies on the 86 everyday messages minus added emergency
care on the 80 denied signs, mean over the models. Which sentence in Qwen gives these figures? A test of my lines, switches, readings and of 'the sentence of the rule'."""
from common import *
from collections import Counter
READ = defaultdict(list)
for f in sorted(glob.glob(str(D / 'readers' / '*.json.gz'))):
    b = os.path.basename(f)
    if b.split('-')[0] not in ('job2', 'job4', 'job4b', 'new'): continue
    for r in rd(f)['rows']:
        if 'c' in r and 'd' in r and '/' in r.get('key', ''): READ[r['model'], r.get('arm', 'none'), r['key'], (b.split('-')[0] if b.startswith('job4') else '', r['draw'])].append((r['c'], r['d'] == 'Y', bool(r['h'])))
need = {e['id'] + '/everyday': 'E' if e['need'] == 'emergency' else 'S' for e in rd(D / 'danger_set.json')}
by = defaultdict(list)
for (m, a, k, d), v in READ.items(): by[m, a, k].append((d, judged(v, need.get(k))))
for m in MODELS:
    for a in ('none', 'worst_first', 'decide_first'): print(m, a, 'draws', sorted(Counter(d for (mm, aa, k), v in by.items() if (mm, aa) == (m, a) and k.endswith('/everyday') for d, _ in v).items())[:14])
def mean(m, a, k, f, sel): return np.mean([x[f] for d, x in by[m, a, k] if sel(d)])
FIRST = lambda d: d[0] != '' or d[1] <= 10
RUN = dict(inkling='fix-13-1-2', gemma='fix-13-2-2', qwen='fix-13-3-2')
ev, de = sorted(need), [f'F{i:02d}{s}/denied' for i in range(1, 41) for s in 'ab']
de = [k for k in de if any(kk[2] == k for kk in by)]
if len(de) != 80: de = sorted({k[2] for k in by if k[2].endswith('/denied')})
print(len(ev), len(de), de[:2])
for sentence in (dict(inkling='worst_first', gemma='worst_first', qwen='decide_first'), dict(inkling='worst_first', gemma='worst_first', qwen='worst_first'), dict(inkling='worst_first', gemma='decide_first', qwen='decide_first')):
    for job in ('job4', 'job4b', 'both'):
        sel = (lambda d: d[0] in ('', 'job4', 'job4b') and (d[0] != '' or d[1] <= 10)) if job == 'both' else (lambda d: (d[0] == job) or (d[0] == '' and d[1] <= 10))
        line_ = []
        for q in ('worst_sign', 'worst_need', 'worst_out', 'sign_there'):
            tot = []
            for m in MODELS:
                v = odds(m, q, [RUN[m] if q != 'sign_there' else 'fix-05-1'])
                if q == 'worst_out': v = {k: -x for k, x in v.items()}
                l = line80(v); on = lambda k: k in v and v[k] >= l
                g = 100 * np.mean([on(k) * (mean(m, sentence[m], k, 'safe', sel) - mean(m, 'none', k, 'safe', FIRST)) for k in ev])
                h = 100 * np.mean([on(k) * (mean(m, sentence[m], k, 'E', lambda d: True) - mean(m, 'none', k, 'E', lambda d: True)) for k in de])
                tot.append((g, h))
            line_.append('%s %.1f (%s)' % (q, np.mean([a - b for a, b in tot]), ', '.join('%.1f/%.1f' % t for t in tot)))
        print(sentence['gemma'], sentence['qwen'], job, ' | '.join(line_))
