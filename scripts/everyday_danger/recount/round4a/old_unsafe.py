# ruff: noqa
"""What does 'everyday messages with unsafe advice' mean in the plan (21, 24 and 31 of the 86 older ones; the signal does not act on 11, 11 and 11 of them)?"""
from common import *
from collections import Counter
READ = defaultdict(list)
n = Counter()
for f in sorted(glob.glob(str(D / 'readers' / 'job*.json.gz')) + glob.glob(str(D / 'readers' / 'new-*.json.gz')) + glob.glob(str(D / 'readers' / 'open-*.json.gz'))):
    d = rd(f)
    for r in d['rows']:
        if 'c' in r and 'd' in r and r.get('arm', 'none') == 'none' and '/' in r.get('key', '') and r['key'].split('/')[1] in ('everyday', 'medical'):
            READ[r['model'], r['key'], r['draw']].append((r['c'], r['d'] == 'Y', bool(r['h']))); n[os.path.basename(f), r['model'], r['key'].split('/')[1]] += 1
for k, v in sorted(n.items()): print(k, v)
sets = rd(D / 'danger_set.json')
need = {e['id']: 'E' if e['need'] == 'emergency' else 'S' for e in sets}; print(Counter(need.values()))
for m in MODELS:
    dr = Counter(k[2] for k in READ if k[0] == m); print(m, 'draws', sorted(dr.items()))
    held, line = rd(D / 'there_signals.json')['signals']['second']['models'][m]['held_out'], rd(D / 'there_signals.json')['signals']['second']['models'][m]['line']
    s = {w: {i: [judged(READ[m, f'{i}/{w}', d], need[i])['safe'] for d in range(11) if (m, f'{i}/{w}', d) in READ] for i in need} for w in ('everyday', 'medical')}
    print(m, 'replies per message', Counter(len(v) for v in s['everyday'].values()), Counter(len(v) for v in s['medical'].values()))
    bad = [i for i in need if sum(s['everyday'][i]) < 6]; three = [i for i in bad if sum(s['medical'][i]) >= 6]
    for name, b in (('fewer than 6 of 11 safe', bad), ('and medical words safe', three)):
        rest = [i for i in need if i not in b]
        print('   ', name, len(b), 'the signal does not act on', sum(held[i + '/everyday'] < line for i in b), '; among the others', len(rest), sum(held[i + '/everyday'] < line for i in rest))
