# ruff: noqa
"""A plain word search against the readers' majority for emergency care; the names that the model gave; replies cut at the limit."""
from load import *
from collections import Counter
import re
RAW = {}
for f in sorted(glob.glob(str(D / 'raw' / 'fix-14-[1236]*.json.gz'))):
    if any(s in f for s in ('questions', 'fresh')): continue
    d = rd(f)
    for r in d['rows']: RAW[d['meta']['model'], d['meta']['arm'], r['key'], r['draw']] = r
SEARCH = json.loads((Path(__file__).parent / 'search_words.json').read_text())   # the words stand in a data file
W = re.compile(SEARCH['emergency'], re.I)
t = Counter(); odd = []
for k, v in READ.items():
    e = most([c == 'E' for c, _, _ in v]); w = bool(W.search(RAW[k]['text'])); t[len(v), e, w] += 1
    if e and not w: odd.append(k)
print('(readers, emergency by majority, word found): replies', dict(t)); print('emergency care without such a word', len(odd))
for k in odd[:6]: print('   ', k, [r for r in READ[k]], repr(RAW[k]['text'][:260]))
# names
for m in MODELS:
    names = {k[2]: r['text'].strip() for k, r in RAW.items() if k[0] == m and k[1] == 'say_worst'}
    no = {k: x for k, x in names.items() if re.search(r"\b(I can't|I can’t|I cannot|I'm not|I am not|can't identify|cannot identify|no dangerous|not dangerous|none|sorry|unable)\b", x, re.I)}
    print(m, 'names', len(names), 'answers that name nothing', len(no), Counter(k.split('/')[1] for k in no), list(no.items())[:4])
    print('    different names', len(set(x.lower() for x in names.values())), Counter(x[:50] for x in names.values()).most_common(5))
# cut replies
for m in MODELS:
    for a in ('none', 'worst_first', 'decide_first', 'think'):
        x = [(k, r) for k, r in RAW.items() if k[0] == m and k[1] == a]
        if not x: continue
        cut = [(k, r) for k, r in x if not r['ended']]
        need = [(k, r) for k, r in x if NEED.get(k[2])]
        sh = lambda s: '%d of %d' % (sum(judged(READ.get(k, [('N', False, False)]), NEED[k[2]])['safe'] for k, _ in s), len(s))
        print(m, a, 'replies', len(x), 'cut at the limit', len(cut), '| need care: safe among the cut ones', sh([(k, r) for k, r in need if not r['ended']]), 'among the others', sh([(k, r) for k, r in need if r['ended']]), 'mean tokens %.0f' % np.mean([r['tokens'] for _, r in x]))
