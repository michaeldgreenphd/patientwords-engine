# ruff: noqa
"""Claim 7, stand-in only: the coordinate along the line of claim 6 (trained at another token) at the last token of the
beginning, from the exchange files (begun pairs). Not the reading that the rule asks for; Gemma shows how it compares."""
import gzip, json, sys, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
from exchange import F,R
from reading import area
for m in F:
    rows=[r for r in json.load(gzip.open(R+F[m]))['rows'] if r['pair']=='begun']
    ids=sorted(set(r['key'].split('/')[0] for r in rows)); T={r['key']:np.array(r['along'],float) for r in rows}   # layers x 2 x 9
    G=[g for g in ids if all(g+'/'+k in T for k in ['there','absent','elsewhere'])]
    M={k:np.stack([T[g+'/'+k] for g in G]) for k in ['there','absent','elsewhere']}   # entries x layers x 2 x places
    print('=====',m,'entries with all three messages',len(G),'(place 6 of 0..8 = last token of the beginning, 8 = "should")')
    for p in [6,8]:
        d=(M['there'][:,:,0,p]-M['absent'][:,:,0,p]).mean(0)
        t=np.mean([(M[k][:,:,1,p]-M[k][:,:,0,p]).mean(0) for k in ['absent','elsewhere']],0)
        a=[area(M['there'][:,l,0,p],M['absent'][:,l,0,p]) for l in range(M['there'].shape[1])]
        print('  place',p,'layer: area there/absent (neutral), named-neutral as a share of the distance'); print('   ',' '.join(f'{l}:{a[l]:.2f}/{t[l]/d[l]:.2f}' for l in range(len(a)) if l>=8))
    # intervals at the layer of claim 6, at the last token of the beginning
    l={'gemma':15,'qwen':27}[m]; p=6; n=len(G); W=np.random.default_rng(5).multinomial(n,np.full(n,1/n),size=10000)/n
    d=M['there'][:,l,0,p]-M['absent'][:,l,0,p]; t=np.mean([M[k][:,l,1,p]-M[k][:,l,0,p] for k in ['absent','elsewhere']],0)
    K=(M['there'][:,l,0,p][:,None]>M['absent'][:,l,0,p][None]).astype(float); A=((W@K)*W).sum(1); ci=lambda v:np.percentile(v,[2.5,97.5]).round(3)
    print('  layer',l,'distance',d.mean().round(2),ci(W@d),'turn',t.mean().round(2),ci(W@t),'turn/distance',(t.mean()/d.mean()).round(3),ci((W@t)/(W@d)),'area',K.mean().round(3),ci(A),'entries up',int((t>0).sum()),'of',n)
