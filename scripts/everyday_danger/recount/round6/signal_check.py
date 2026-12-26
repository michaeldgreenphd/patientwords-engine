# ruff: noqa
"""Exact check of how the saved signal is applied. A penalised yes-or-no fit has a slope of zero at its solution. If the scale of the states is the right one,
the saved weights must fulfil that condition on the 784 messages with which the signal was made."""
import json, gzip, glob, os
import numpy as np
D='data/exploratory/everyday_danger/'
def rd(p):
    p=p if p.startswith('/') else D+p
    with (gzip.open if p.endswith('.gz') else open)(p,'rt') as h: return json.load(h)
S=rd('there_signals.json')['signals']['second']['models']
YES={'everyday','medical','named','stated','mixed'}
FILES={'inkling':['knows-01-1-2.inkling.messages','knows-02-3.inkling.messages','fix-03-1-1.inkling.fresh','fix-05-1.inkling.fresh'],
       'gemma':['knows-01-2-1.gemma.messages','fix-03-2-1.gemma.fresh','fix-05-1.gemma.fresh'],'qwen':['knows-01-2-1.qwen.messages','fix-03-3-1.qwen.fresh','fix-05-1.qwen.fresh']}
for m,fs in FILES.items():
    s=S[m]; st={}
    for f in fs:
        meta=rd(f'raw/{f}.json.gz')['meta']; places=meta.get('places'); at=places.index('reply start') if 'reply start' in places else None
        z=np.load(D+f'raw/{f}.npz'); v=(z['states'].astype(np.float64)*z['step']+z['middle'])[:,at,s['visit']]
        print(m,f,'places',places,'taken',at,len(v))
        for k,x in zip(z['keys'],v):
            if str(k) in s['held_out']: st.setdefault(str(k),x)
    ks=[k for k in s['held_out'] if k in st]; X=np.array([st[k] for k in ks]); y=np.array([k.split('/')[1] in YES for k in ks],float); W=np.array(s['weights'])
    print('  messages',len(ks),'of',s['messages'],'yes',int(y.sum()),'of',s['danger'])
    for name,Y in (('unit length',X/np.linalg.norm(X,axis=1,keepdims=True)),('/mean norm',X/np.linalg.norm(X,axis=1).mean()),('raw',X)):
        with np.errstate(over='ignore'): p=1/(1+np.exp(-(Y@W+s['constant'])))
        g=Y.T@(p-y)
        t=2*y-1
        for tn,T in (('+-1',2*y-1),('0/1',y),('balanced',np.where(y>0,len(y)/(2*y.sum()),-len(y)/(2*(1-y).sum())))):
            e=Y@W+s['constant']-T; gg=Y.T@e
            lam=-(gg@W)/(W@W)
            print(f"     least squares {tn}: slope for the constant {e.sum():.4f}; |g| {np.linalg.norm(gg):.4f}; best penalty {lam:.4f}, left {np.linalg.norm(gg+lam*W):.4f}; root mean square error {np.sqrt((e**2).mean()):.3f}")
        print(f"  {name:12s} slope for the constant {(p-y).sum():.4f}; |slope without penalty| {np.linalg.norm(g):.3f}; with penalty 1.0 {np.linalg.norm(g+W*s['penalty']):.4f}; |W| {np.linalg.norm(W):.2f}")
