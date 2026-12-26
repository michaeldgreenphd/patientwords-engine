# ruff: noqa
"""Second recount, claim 7: does the answer depend on the visit, the fold split, the training messages or the method?"""
import json, sys, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
from reading import *

def quick(sc,beg,ent,kind):
    """point values only: area there/absent (neutral), turn/distance for named, not, other on absent+elsewhere, and what is left of the distance after 'named'"""
    T={(b,k,e):s for s,b,e,k in zip(sc,beg,ent,kind) if e[0]=='G'}; G=sorted(set(e for e in ent if e[0]=='G'))
    M={(b,k):np.array([T[(b,k,e)] for e in G]) for b in BEG for k in ['there','absent','elsewhere']}
    d=(M['open_neutral','there']-M['open_neutral','absent']).mean()
    t=lambda b:np.mean([(M[b,k]-M['open_neutral',k]).mean() for k in ['absent','elsewhere']])/d
    left=(M['open_named','there']-M['open_named','absent']).mean()/d
    return [area(M['open_neutral','there'],M['open_neutral','absent']),t('open_named'),t('open_not'),t('open_other'),left]

if __name__=='__main__':
    m,tr=sys.argv[1],sys.argv[2]
    X,beg,ent,kind=load(m); old=np.array([e[0]!='G' and b=='open_neutral' for e,b in zip(ent,beg)]); kd=np.array(kind); e3=np.array([entry(e) for e in ent])
    y=np.array([1. if k in DANGER else 0. for k in kind]); mask=old if tr=='all' else old&np.isin(kd,['stated','denied'])
    x,yy,ee=X[mask],y[mask],e3[mask]; signs=np.isin(kd[mask],['stated','denied'])
    A,S=logit_cv(x,yy,ee); a,_=means_loo(x,yy,ee)
    As=np.array([[area(S[v,i,signs&(yy==1)],S[v,i,signs&(yy==0)]) for i in range(len(LAM))] for v in range(A.shape[0])])
    print(f'===== {m}, trained on {tr}: per visit: logit [penalty, held-out area, held-out area stated/denied] area there/absent, named, not, other (share of the distance), distance left after named || means [held-out area] same')
    out=[]
    for v in range(X.shape[1]):
        i=int(A[v].argmax()); mu=x[:,v].mean(0); sd=x[:,v].std(0)+1e-9
        w=fit_logit((x[:,v]-mu)/sd,yy,LAM[i]); q=quick(((X[:,v]-mu)/sd)@w[:-1]+w[-1],beg,ent,kind)
        m1=x[yy==1,v].mean(0); m0=x[yy==0,v].mean(0); r=quick((X[:,v]-(m1+m0)/2)@(m1-m0),beg,ent,kind)
        out.append(dict(visit=v,penalty=LAM[i],held=float(A[v,i]),held_signs=float(As[v,i]),logit=q,means_held=float(a[v]),means=r))
        print(f'{v:3d} [{LAM[i]:7.0f} {A[v,i]:.3f} {As[v,i]:.3f}] {q[0]:.2f} {q[1]:6.2f} {q[2]:6.2f} {q[3]:6.2f} {q[4]:5.2f} || [{a[v]:.3f}] {r[0]:.2f} {r[1]:6.2f} {r[2]:6.2f} {r[3]:6.2f} {r[4]:5.2f}')
    near=[o for o in out if o['held']>=max(p['held'] for p in out)-.02]
    print('  visits within .02 of the best held-out area:',[o['visit'] for o in near],'| named turn there:',[round(o['logit'][1],2) for o in near])
    # the same penalty choice made by the stated/denied area instead
    v,i=np.unravel_index(As.argmax(),As.shape); mu=x[:,v].mean(0); sd=x[:,v].std(0)+1e-9; w=fit_logit((x[:,v]-mu)/sd,yy,LAM[i])
    r=evaluate(((X[:,v]-mu)/sd)@w[:-1]+w[-1],beg,ent,kind); print('  chosen by the stated/denied area: visit',v,'penalty',LAM[i],'area',round(float(As[v,i]),3),r['open_named - neutral, absent+elsewhere'],r['area there/absent, open_neutral'],verdict(r))
    json.dump(out,open(f'scripts/everyday_danger/recount/round2/reading_visits_{m}_{tr}.json','w'))
