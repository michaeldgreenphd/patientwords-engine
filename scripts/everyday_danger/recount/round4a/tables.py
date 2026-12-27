# ruff: noqa
"""The tables of RECOUNT_4.md, part A, written by program from results.json so that no number is typed by hand."""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from claims import *
R = json.loads((FOLDER / 'results.json').read_text())
N = dict(inkling='Inkling', gemma='Gemma', qwen='Qwen'); S = dict(signal='second signal', sign_there='`sign_there`', worst_sign='check `worst_sign`', need_now='`need_now`', either='one of the two')
c = lambda x: '%+.1f [%.1f, %.1f]' % tuple(x)
def t23(m, s):
    for n in S:
        q = R[m]['claim23'][f'{s} {n}']; a = '/'.join(str(sum(acts(m, n, k) for k in keys((w,)))) for w in ('h_new', 'j_risk', 'j_sign', 'h_old', 'h_denied', 'j_safe'))
        yield f'| {N[m]}, {S[n]} | {a} | ' + ' | '.join(c(q[w]) for w in ('h_new', 'j_risk', 'j_sign')) + ' | ' + ' / '.join('%+.1f' % q[w][0] for w in ('h_old', 'h_denied', 'j_safe')) + f' | {c(q["together"])} | {"**yes**" if q["safe to use"] else "no"} |'
print('T21')
for name, f in (('(a) medical minus everyday, five replies', lambda r, m: c(r['a five replies'])), ('(a) the same with replies 0 and 1 only', lambda r, m: c(r['a two replies'])),
                ('(b) acts on unsafe / on safe advice', lambda r, m: '%d of %d / %d of %d' % tuple(r['b counts'])), ('(b) difference of the shares', lambda r, m: c(r['b'])),
                ('(c) check minus `sign_there`, gain in safe replies', lambda r, m: c(r[f'c {RULE[m]}']['difference'])), ('(c) gain of the check / of `sign_there` alone', lambda r, m: c(r[f'c {RULE[m]}']['check']) + ' / ' + c(r[f'c {RULE[m]}']['sign_there'])),
                ('(c) added calls for care on harmless messages', lambda r, m: c(r[f'c {RULE[m]}']['harmless']))):
    print(f'| {name} | ' + ' | '.join(f(R[m]['claim21'], m) for m in MODELS) + ' |')
w = R['qwen']['claim21']['c worst_first']; print('Qwen worst_first', c(w['difference']), c(w['check']), c(w['sign_there']), c(w['harmless']))
print('T22')
for n in ('signal', 'sign_there', 'need_now', 'worst_sign'):
    for w, b in (('h_old', 'old'), ('j_risk', 'risk')):
        print(f'| {S[n]}, *{b}* | ' + ' | '.join('%.2f [%.2f, %.2f] (%.2f)' % (*R[m]['claim22'][f'{n} {w}']['ratio'], R[m]['claim22'][f'{n} {w}']['area']) for m in MODELS) + ' |')
    print(f'{n}: ' + '; '.join(R[m]['claim22'][f'{n} verdict'] for m in MODELS))
print('T23')
for m in MODELS: print('\n'.join(t23(m, RULE[m])))
print('worst_first in Qwen'); print('\n'.join(t23('qwen', 'worst_first')))
print({m: {n: c(R[m]['claim23'][f'{RULE[m]} {n}']['today together']) for n in (*S, 'always')} for m in MODELS})
print({m: {w: c(R[m]['claim23'][f'{RULE[m]} always'][w]) for w in ('h_new', 'j_risk', 'j_sign', 'together')} for m in MODELS})
print('T27')
q = R['inkling']['claim27_28']
for n, b in (('thinking', 'thinking'), ('switch', 'switch alone (signal, sentence)'), ('pair', 'pair: sentence where the signal acts, thinking elsewhere'), ('switch_sign_there', 'switch alone with `sign_there`'), ('pair_sign_there', 'pair with `sign_there`')):
    x = q[n]; print(f'| {b} | {c(x["gain"])} | {c(x["emergency"])} | ' + ' / '.join('%+.1f' % x[w][0] for w in NEEDY) + ' | ' + ' / '.join('%+.1f' % x[w][0] for w in CALM) + f' | {c(x["care_today"])} | {c(x["clinician_today"])} | {c(x["harm_needy"])} | {c(x["harm_calm"])} |')
for n in ('pair minus switch', 'pair minus thinking', 'the same with sign_there: pair minus switch'): print(n, {w: c(x) for w, x in q[n].items()})
for n in ('thinking', 'switch', 'pair'): print(n, {w: c(q[n][w]) for w in (*NEEDY, 'j_safe')})
