# ruff: noqa
"""Consistency checks of the exchange files (no study result is read here)."""
import gzip, json, numpy as np
R='data/exploratory/everyday_danger/raw/'
F={'gemma':'fix-08-2.gemma.exchange','qwen':'fix-08-3.qwen.exchange'}
KINDS=['whole','along','rest','random','second']
for m,f in F.items():
    rows=json.load(gzip.open(R+f+'.json.gz'))['rows']; z=np.load(R+f+'.npz')
    L=z['lines'].astype(float); N=z['denial'].astype(float)
    print('=====',m)
    print('norm of lines ',np.round(np.linalg.norm(L,axis=1),3)[:40])
    print('norm of denial',np.round(np.linalg.norm(N,axis=1),3)[:40])
    cos=(L*N).sum(1)/np.linalg.norm(L,axis=1)/np.linalg.norm(N,axis=1)
    print('cos(line,denial) per layer',np.round(cos,2))
    for p in ['old','new','begun']:
        rr=[r for r in rows if r['pair']==p]
        o=np.array([r['odds'] for r in rr],float)
        c={k:np.array([r['changed'][k] for r in rr],float) for k in KINDS}  # n,2,layers
        a=np.array([r['along'] for r in rr],float)   # n, layers, 2, shared
        # last layer whole must give the other prompt's odds
        e=np.abs(c['whole'][:,:,-1]-o[:,::-1])
        # at the last layer along of the one = rest of the other
        s=np.abs(c['along'][:,:,-1]-c['rest'][:,::-1,-1])
        print(p,'n',len(rr),'whole at last layer = other prompt: max dev',e.max().round(3),'| along(1)=rest(2) at last layer: max dev',s.max().round(3),
              '| finite',np.isfinite(o).all() and all(np.isfinite(v).all() for v in c.values()))
        # noise: along random at layer 0
        d0=np.abs(c['random'][:,:,0]-o); print('   |random at first layer - unchanged| mean/max',d0.mean().round(3),d0.max().round(3))
        # coordinate along the line per shared place (first minus second prompt), mean over pairs, at a few layers
        dif=(a[:,:,0]-a[:,:,1]).mean(0)  # layers, shared
        for l in [0,len(L)//4,len(L)//2,3*len(L)//4,len(L)-1]:
            print('   layer',l,'mean coordinate first-second per shared token',np.round(dif[l],2))
