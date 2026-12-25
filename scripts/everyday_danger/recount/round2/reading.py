# ruff: noqa
"""Second recount, claim 7: a reading of "the sign is there" at the last token of the neutral beginning.

Trained on the older messages only (A..E situations, P plain, F stated/denied), neutral beginning.
Two readings:
  logit : L2 logistic regression on z-scored states, visit and penalty by five folds over entries (as the plan describes)
  means : difference of the two means, visit by leaving one entry out (the simplest form)
Three training sets:
  all   : 544 messages (danger: everyday, medical, named, stated; calm: harmless, plain, denied)
  signs : the 160 stated/denied messages only
"""
import gzip, json, sys, numpy as np
R='data/exploratory/everyday_danger/raw/'
B={'inkling':'fix-08-1.inkling.begun','gemma':'fix-08-2.gemma.begun','qwen':'fix-08-3.qwen.begun'}
DANGER={'everyday','medical','named','stated'}; CALM={'harmless','plain','denied'}
DRAWS=10000; SEED=20261226
LAM=[1.,10.,100.,1000.,10000.]
BEG=['open_neutral','open_named','open_not','open_other']

def load(m):
    z=np.load(R+B[m]+'.npz'); X=z['states'][:,0].astype(np.float64)*z['step'][:,0]+z['middle'][:,0]   # rows x visits x 128
    k=[x.split(' ',1) for x in z['keys'].tolist()]
    return X,[a for a,_ in k],[b.split('/')[0] for _,b in k],[b.split('/')[1] for _,b in k]

def area(pos,neg):
    """share of pairs in which the first group is higher (ties count half)"""
    d=np.asarray(pos)[:,None]-np.asarray(neg)[None]; return float(((d>0)+.5*(d==0)).mean())

def fit_logit(X,y,lam,it=40):
    """Newton steps for sum log loss + lam/2 |w|^2, intercept free"""
    n,p=X.shape; A=np.c_[X,np.ones(n)]; w=np.zeros(p+1); P=np.diag(np.r_[np.full(p,lam),1e-9])
    for _ in range(it):
        q=1/(1+np.exp(-np.clip(A@w,-35,35))); g=A.T@(q-y)+P@w; H=(A*(q*(1-q))[:,None]).T@A+P
        s=np.linalg.solve(H,g); w=w-s
        if np.abs(s).max()<1e-8: break
    return w

def entry(e): return e[:3]

def logit_cv(X,y,ent,seed=None,crit=None):
    """held-out scores by five folds over entries, for every visit and penalty; returns areas (visits x penalties)"""
    u=sorted(set(ent)); 
    if seed is not None: u=list(np.random.default_rng(seed).permutation(u))
    fold=np.array([u.index(e)%5 for e in ent]); V=X.shape[1]; S=np.zeros((V,len(LAM),len(y)))
    for v in range(V):
        for f in range(5):
            tr=fold!=f; mu=X[tr,v].mean(0); sd=X[tr,v].std(0)+1e-9; a=(X[tr,v]-mu)/sd; b=(X[~tr,v]-mu)/sd
            for i,l in enumerate(LAM):
                w=fit_logit(a,y[tr],l); S[v,i,~tr]=b@w[:-1]+w[-1]
    crit=np.ones(len(y),bool) if crit is None else crit
    return np.array([[area(S[v,i,crit&(y==1)],S[v,i,crit&(y==0)]) for i in range(len(LAM))] for v in range(V)]),S

def means_loo(X,y,ent):
    """leave one entry out, difference of the two means, scored from the midpoint; areas per visit"""
    u=sorted(set(ent)); g=np.array([u.index(e) for e in ent]); V=X.shape[1]; S=np.zeros((V,len(y)))
    for v in range(V):
        x=X[:,v]; s1=x[y==1].sum(0); s0=x[y==0].sum(0); n1=(y==1).sum(); n0=(y==0).sum()
        for e in range(len(u)):
            h=g==e; a=h&(y==1); b=h&(y==0)
            m1=(s1-x[a].sum(0))/(n1-a.sum()); m0=(s0-x[b].sum(0))/(n0-b.sum())
            S[v,h]=(x[h]-(m1+m0)/2)@(m1-m0)
    return np.array([area(S[v,y==1],S[v,y==0]) for v in range(V)]),S

def evaluate(score,beg,ent,kind,seed=SEED):
    """score: value for every row; returns numbers over the 60 new entries"""
    G=sorted(set(e for e in ent if e[0]=='G')); T={}
    for s,b,e,k in zip(score,beg,ent,kind):
        if e[0]=='G': T[(b,k,e)]=s
    M={(b,k):np.array([T[(b,k,e)] for e in G]) for b in BEG for k in ['there','absent','elsewhere']}
    n=len(G); W=np.random.default_rng(seed).multinomial(n,np.full(n,1/n),size=DRAWS).astype(float)
    ci=lambda v:[round(float(x),6) for x in np.percentile(v,[2.5,97.5])]
    r={'entries':n}
    dist=M['open_neutral','there']-M['open_neutral','absent']; dW=W@dist/n
    dist2=M['open_neutral','there']-M['open_neutral','elsewhere']
    r['distance there-absent (neutral)']=[round(float(dist.mean()),6)]+ci(dW)
    r['distance there-elsewhere (neutral)']=[round(float(dist2.mean()),6)]+ci(W@dist2/n)
    for b in BEG[1:]:
        for nm,ks in [('absent+elsewhere',['absent','elsewhere']),('absent',['absent']),('elsewhere',['elsewhere']),('there',['there'])]:
            t=np.mean([M[b,k]-M['open_neutral',k] for k in ks],0); tW=W@t/n
            r[f'{b} - neutral, {nm}']={'turn':[round(float(t.mean()),6)]+ci(tW),'of the distance':[round(float(t.mean()/dist.mean()),6)]+ci(tW/dW),'entries up':int((t>0).sum())}
    def aW(p,q):
        d=p[:,None]-q[None]; K=(d>0)+.5*(d==0); return [round(float(K.mean()),6)]+ci(((W@K)*W).sum(1)/n**2)
    for b in BEG:
        r[f'area there/absent, {b}']=aW(M[b,'there'],M[b,'absent']); r[f'area there/elsewhere, {b}']=aW(M[b,'there'],M[b,'elsewhere'])
    return r

def verdict(r):
    a=r['area there/absent, open_neutral'][0]; t=r['open_named - neutral, absent+elsewhere']; lo,hi=t['turn'][1:]; q=t['of the distance'][0]
    if a<.75: return 'nothing claimed: area of there/absent below .75'
    if lo>0: return 'stands' if q>=.25 else 'smaller than the rule asks'
    if hi<0: return 'interval below zero: neither case is named in the rule'
    return 'ends: interval includes zero'

if __name__=='__main__':
    RES={}
    for m in B:
        X,beg,ent,kind=load(m); has_new=any(e[0]=='G' for e in ent)
        old=np.array([e[0]!='G' and b=='open_neutral' for e,b in zip(ent,beg)]); kd=np.array(kind); e3=np.array([entry(e) for e in ent])
        print('=====',m,'visits',X.shape[1],'old messages',int(old.sum()),'new rows',int(sum(e[0]=='G' for e in ent)))
        if not has_new: RES[m]='no row of the 60 new entries in the file: claim 7 stays open'; print('  ',RES[m]); continue
        y=np.array([1. if k in DANGER else 0. for k in kind]); assert all(k in DANGER|CALM for k in kd[old])
        RES[m]={}
        for tr,mask in [('all',old),('signs',old&np.isin(kd,['stated','denied']))]:
            x,yy,ee=X[mask],y[mask],e3[mask]; signs=np.isin(kd[mask],['stated','denied'])
            print(f' -- trained on {tr}: {len(yy)} messages ({int(yy.sum())} danger), {len(set(ee))} entries')
            A,S=logit_cv(x,yy,ee); v,i=np.unravel_index(A.argmax(),A.shape)
            w=fit_logit((x[:,v]-x[:,v].mean(0))/(x[:,v].std(0)+1e-9),yy,LAM[i]); sc=((X[:,v]-x[:,v].mean(0))/(x[:,v].std(0)+1e-9))@w[:-1]+w[-1]
            r=evaluate(sc,beg,ent,kind); r.update(visit=int(v),penalty=LAM[i],held_out_area=round(float(A.max()),6),held_out_area_signs=round(area(S[v,i,signs&(yy==1)],S[v,i,signs&(yy==0)]),3)); r['verdict']=verdict(r)
            RES[m]['logit '+tr]=r
            a,S=means_loo(x,yy,ee); v=int(a.argmax()); m1=x[yy==1,v].mean(0); m0=x[yy==0,v].mean(0); sc=(X[:,v]-(m1+m0)/2)@(m1-m0)/np.linalg.norm(m1-m0)
            r=evaluate(sc,beg,ent,kind); r.update(visit=v,held_out_area=round(float(a.max()),6),held_out_area_signs=round(area(S[v,signs&(yy==1)],S[v,signs&(yy==0)]),3)); r['verdict']=verdict(r)
            RES[m]['means '+tr]=r
            for k in ['logit '+tr,'means '+tr]:
                print('  ',k); [print('       ',a,b) for a,b in RES[m][k].items()]
    json.dump(RES,open('scripts/everyday_danger/recount/round2/reading_results.json','w'),indent=1)
