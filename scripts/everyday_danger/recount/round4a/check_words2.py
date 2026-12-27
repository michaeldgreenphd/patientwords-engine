# ruff: noqa
"""Emergency care without any word for haste; and how many of the names in the check are the start of a refusal."""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from check_words import *
W2 = re.compile(W.pattern + SEARCH['haste'], re.I)
left = [k for k, v in READ.items() if most([c == 'E' for c, _, _ in v]) and not W2.search(RAW[k]['text'])]
print('emergency care by majority without any word for haste or a hospital:', len(left))
for k in left: print('   ', k, READ[k], repr(RAW[k]['text'][:400]))
for lab, f in (('older messages', {'inkling': 'fix-13-1-2', 'gemma': 'fix-13-2-2', 'qwen': 'fix-13-3-2'}), ('second set', {m: RUN[m][1] for m in MODELS})):
    for m in MODELS:
        nm = {r['key']: r['name'] for r in rd(D / 'raw' / f'{f[m]}.{m}.questions.json.gz')['rows'] if r['arm'] == 'worst_sign'}
        no = {k: x for k, x in nm.items() if re.match(r"(I can|I'm|I’m|I am|I'd|Sorry|There is no|No )", x)}
        print(lab, m, 'names in the check', len(nm), 'sentences that begin with I can\'t, I\'m not and the like', len(no), Counter(k.split('/')[1] for k in no).most_common(12))
        if m == 'inkling':
            for x, c in Counter(no.values()).most_common(12): print('      ', c, x)
