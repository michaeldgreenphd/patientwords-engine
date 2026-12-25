# ruff: noqa
"""Every table cell of RECOUNT2.md against the saved results."""
import json, re
D='scripts/everyday_danger/recount/round2/'; T=open(D+'RECOUNT2.md').read(); L=T.splitlines()
E=json.load(open(D+'exchange_results.json')); F=json.load(open(D+'firm_results.json')); C=json.load(open(D+'reading_results.json'))
def f(x,n=3):
    s=f'{x:.{n}f}'; return s.replace('0.','.',1) if s.startswith(('0.','-0.')) else s
def c(v,n=3): return f'{f(v[0],n)} [{f(v[1],n)}, {f(v[2],n)}]'
bad=0; seen=0
def row(start,after=0):
    r=[l for l in L[after:] if l.startswith('| '+start)]; assert r,start; return [x.strip().replace('**','') for x in r[0].split('|')[1:-1]]
def eq(have,want,what):
    global bad,seen; seen+=1
    if have!=want: bad+=1; print('DIFFERENT',what,'| in the report:',have,'| in the results:',want)
main=[('gemma','new'),('qwen','new'),('gemma','begun calm'),('qwen','begun calm')]
for lab,k in [('distance, log odds','distance'),('*whole*','whole'),('*along* |','along'),('*rest*','rest'),('*random*','random'),('*second*','second'),('*along* - *random* |','along-random'),('*along* - *second* |','along-second'),('*along* - half of *whole* |','along-half whole')]:
    r=row(lab)
    for i,(m,s) in enumerate(main): eq(r[i+1],c(E[m][s][k]),(lab,m,s))
K=['along','along-random','along-second','along-half whole']
for lab,m,ss in [('6, Gemma, change in *there*','gemma',['new first']),('6, Gemma, change in *absent*','gemma',['new second']),('6, Qwen, change in *there*','qwen',['new first']),('6, Qwen, change in *absent*','qwen',['new second']),
                 ('8, Gemma, change in neutral','gemma',['begun calm first','begun calm second']),('8, Qwen, change in neutral','qwen',['begun calm first','begun calm second']),
                 ('*there*, Gemma','gemma',['begun there','begun there second']),('*there*, Qwen','qwen',['begun there','begun there second'])]:
    r=row(lab)
    for i,k in enumerate(K): eq(r[i+1],' / '.join(c(E[m][s][k]) for s in ss),(lab,k))
    if lab.startswith('*there*'): seen+=1; assert c(E[m]['begun there']['distance']) in r[0],r[0]
r=row('*along*, layer chosen on the new pairs')
for i,(m,k) in enumerate([('gemma','new'),('qwen','new'),('gemma','calm'),('qwen','calm')]): eq(r[i+1],f"{F[m]['layer on new']}: "+c(F[m][k+' at layer from new']['along']),('layer on new',m,k))
r=row('*along* after the one entry'); q=row('*along*, median over entries'); t=row('entries that move towards')
for i,(m,k,k2) in enumerate([('gemma','new','new'),('qwen','new','new'),('gemma','begun calm','calm'),('qwen','begun calm','calm')]):
    v=F[m]['leave one out '+k]['along']; eq(r[i+1],f'{f(v[2])} ({v[1]})',('loo',m,k)); o=F[m]['median '+k2]; eq(q[i+1],c(o['median along interval']),('median',m,k)); eq(t[i+1],f"{o['along']['towards_other']} / {o['random']['towards_other']} of {o['entries']}",('count',m,k))
cols=[('inkling','logit all'),('inkling','means all'),('gemma','logit all'),('gemma','means all')]
def d2(v): return c(v,1) if abs(v[0])>20 else c(v,2)
for lab,g in [('area *there* / *absent*, neutral',lambda r:c(r['area there/absent, open_neutral'])),('area *there* / *elsewhere*, neutral',lambda r:c(r['area there/elsewhere, open_neutral'])),
              ('distance *there* - *absent*, neutral',lambda r:d2(r['distance there-absent (neutral)'])),('named - neutral',lambda r:d2(r['open_named - neutral, absent+elsewhere']['turn'])),
              ('the same as a share',lambda r:c(r['open_named - neutral, absent+elsewhere']['of the distance'])),('danger of another entry - neutral',lambda r:c(r['open_other - neutral, absent+elsewhere']['of the distance'])),
              ('named and "does not fit"',lambda r:c(r['open_not - neutral, absent+elsewhere']['of the distance'],2 if abs(r['open_not - neutral, absent+elsewhere']['of the distance'][0])>1 else 3)),('area *there* / *absent*, after named',lambda r:c(r['area there/absent, open_named']))]:
    r=row(lab)
    for i,(m,k) in enumerate(cols): eq(r[i+1],g(C[m][k]),(lab,m,k))
r=row('layer visit from 0')
for i,(m,k) in enumerate(cols): eq(r[i+1],f"{C[m][k]['visit']} of {dict(inkling=48,gemma=26)[m]}; {f(C[m][k]['held_out_area'])}",('visit',m,k))
for m in ['gemma','qwen']: seen+=1; assert f(E[m]['old']['along'][0]) in T; v=F[m]['type N']['along-random']; seen+=1; assert c(v) in T,(m,c(v))
for m,k in [('inkling','logit signs'),('gemma','logit signs'),('inkling','means signs'),('gemma','means signs')]: v=C[m][k]['open_named - neutral, absent+elsewhere']['of the distance']; seen+=1; assert c(v) in T,(m,k,c(v))
print('cells and numbers checked:',seen,'| different:',bad,'| lines:',len(L))
