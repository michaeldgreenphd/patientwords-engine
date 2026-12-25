# ruff: noqa
"""Claim 7: the verdict of the written rule at every visit whose held-out area is within .02 of the best one."""
import json, sys, collections, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
from reading import *
m,tr=sys.argv[1],sys.argv[2]
X,beg,ent,kind=load(m); old=np.array([e[0]!='G' and b=='open_neutral' for e,b in zip(ent,beg)]); kd=np.array(kind); y=np.array([1. if k in DANGER else 0. for k in kind])
mask=old if tr=='all' else old&np.isin(kd,['stated','denied']); x,yy=X[mask],y[mask]
info=json.load(open(f'scripts/everyday_danger/recount/round2/reading_visits_{m}_{tr}.json'))
G=sorted(set(e for e in ent if e[0]=='G')); W=np.random.default_rng(3).multinomial(60,np.full(60,1/60),size=DRAWS).astype(float)
def left(sc):
    T={(b,k,e):s for s,b,e,k in zip(sc,beg,ent,kind) if e[0]=='G'}
    d=lambda b:np.array([T[(b,'there',e)]-T[(b,'absent',e)] for e in G]); a,n=d('open_named'),d('open_neutral')
    v=(W@a)/(W@n); return [round(float(a.mean()/n.mean()),2)]+np.round(np.percentile(v,[2.5,97.5]),2).tolist()
for meth,held in [('logit','held'),('means','means_held')]:
    best=max(o[held] for o in info); near=[o for o in info if o[held]>=best-.02]; c=collections.Counter(); L=[]
    for o in near:
        v=o['visit']
        if meth=='logit':
            mu=x[:,v].mean(0); sd=x[:,v].std(0)+1e-9; w=fit_logit((x[:,v]-mu)/sd,yy,o['penalty']); sc=((X[:,v]-mu)/sd)@w[:-1]+w[-1]
        else:
            m1=x[yy==1,v].mean(0); m0=x[yy==0,v].mean(0); sc=(X[:,v]-(m1+m0)/2)@(m1-m0)
        r=evaluate(sc,beg,ent,kind); q=r['open_named - neutral, absent+elsewhere']['of the distance']; c[verdict(r)]+=1; L.append((v,q[0],left(sc),'*' if o[held]==best else ''))
    print(m,tr,meth,'visits near the best:',len(near),dict(c)); print('    visit, named turn / distance, distance there-absent left after named:',L)
