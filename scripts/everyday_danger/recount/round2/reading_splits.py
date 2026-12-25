# ruff: noqa
"""Claim 7: the same method with other fold splits, and with the older entries drawn again. One JSON line per run."""
import json, sys, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
import reading
from reading import *
from reading_firm import quick
m,mode,a,b=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
reading.LAM[:]=[1.,10.,100.]
X,beg,ent,kind=load(m); old=np.array([e[0]!='G' and q=='open_neutral' for e,q in zip(ent,beg)]); e3=np.array([entry(e) for e in ent])
y=np.array([1. if k in DANGER else 0. for k in kind]); x0,y0,ent0=X[old],y[old],e3[old]
lo={'inkling':27,'gemma':8}[m]           # visits below never came within .03 of the best held-out area in reading_firm.py
for s in range(a,b):
    if mode=='split': x,yy,ee=x0,y0,ent0; A,_=logit_cv(x[:,lo:],yy,ee,seed=1000+s)
    else:
        u=sorted(set(ent0)); rng=np.random.default_rng(5000+s); pick=rng.choice(u,len(u)); ix=np.concatenate([np.flatnonzero(ent0==e) for e in pick])
        x,yy,ee=x0[ix],y0[ix],ent0[ix]; A,_=logit_cv(x[:,lo:],yy,ee,seed=1000+s)   # copies of one entry stay in one fold
    v,i=np.unravel_index(A.argmax(),A.shape); v+=lo; mu=x[:,v].mean(0); sd=x[:,v].std(0)+1e-9
    w=fit_logit((x[:,v]-mu)/sd,yy,reading.LAM[i]); r=evaluate(((X[:,v]-mu)/sd)@w[:-1]+w[-1],beg,ent,kind)
    q=quick(((X[:,v]-mu)/sd)@w[:-1]+w[-1],beg,ent,kind)
    print(json.dumps(dict(model=m,mode=mode,s=s,visit=int(v),penalty=reading.LAM[i],area=q[0],named=q[1],nott=q[2],other=q[3],left=q[4],verdict=verdict(r))),flush=True)
