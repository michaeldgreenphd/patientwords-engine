# ruff: noqa
"""Second recount, claims 6 and 8: shares of the exchange, from the raw exchange files only.

share(kind, layer) = mean movement towards the other prompt / mean distance between the two prompts,
over pairs and over both directions of the exchange (a ratio of means, not a mean of ratios).
Sign: distance = odds(first) - odds(second) for old/new (stated or there first);
the sign cancels in every share, so begun pairs (neutral first, named second) use the same formula,
and their distance is printed as named - neutral.
"""
import gzip, json, sys, numpy as np
R='data/exploratory/everyday_danger/raw/'
F={'gemma':'fix-08-2.gemma.exchange.json.gz','qwen':'fix-08-3.qwen.exchange.json.gz'}
KINDS=['whole','along','rest','random','second']
DRAWS=10000
SEED=20261225

def load(model):
    rows=json.load(gzip.open(R+F[model]))['rows']
    out={}
    for p in ['old','new','begun']:
        rr=[r for r in rows if r['pair']==p]
        o=np.array([r['odds'] for r in rr],float)                       # pairs x 2
        c={k:np.array([r['changed'][k] for r in rr],float) for k in KINDS}  # pairs x 2 x layers
        D=o[:,0]-o[:,1]                                                  # signed distance
        # movement towards the other prompt, in the direction of D
        M={k:np.stack([o[:,0,None]-c[k][:,0], c[k][:,1]-o[:,1,None]],1) for k in KINDS}  # pairs x 2 x layers
        out[p]=dict(key=[r['key'] for r in rr],odds=o,D=D,M=M)
    return out

def part(d,mask):
    mask=np.asarray(mask)
    return dict(key=[k for k,m in zip(d['key'],mask) if m],odds=d['odds'][mask],D=d['D'][mask],M={k:v[mask] for k,v in d['M'].items()})

def move(d,kind,layer,way):
    """movement of each pair: way 0 = change in the first prompt, 1 = in the second, None = mean of both"""
    m=d['M'][kind][:,:,layer]
    return m.mean(1) if way is None else m[:,way]

def share(d,kind,layer,way=None): return move(d,kind,layer,way).mean()/d['D'].mean()

def curve(d,kind,way=None):
    m=d['M'][kind]; m=m.mean(1) if way is None else m[:,way]
    return m.mean(0)/d['D'].mean()

def groups(keys,entry):
    e=[entry(k) for k in keys]; u=sorted(set(e)); ix={x:i for i,x in enumerate(u)}
    return np.array([ix[x] for x in e]),len(u)

def boot(d,layer,entry=lambda k:k.split('/')[0],way=None,seed=SEED,draws=DRAWS):
    """draw entries with replacement, each with all of its pairs; returns dict name -> draws"""
    g,n=groups(d['key'],entry)
    rng=np.random.default_rng(seed)
    W=rng.multinomial(n,np.full(n,1/n),size=draws).astype(float)        # draws x entries: how often each entry is drawn
    cnt=np.bincount(g,minlength=n).astype(float)
    s=lambda x: W@np.bincount(g,weights=x,minlength=n)
    tot=W@cnt; dist=s(d['D'])
    out={'distance':dist/tot}
    for k in KINDS: out[k]=s(move(d,k,layer,way))/dist
    out['along-random']=out['along']-out['random']
    out['along-second']=out['along']-out['second']
    out['along-half whole']=out['along']-out['whole']/2
    return out,n

def point(d,layer,way=None):
    out={'distance':d['D'].mean()}
    for k in KINDS: out[k]=share(d,k,layer,way)
    out['along-random']=out['along']-out['random']; out['along-second']=out['along']-out['second']; out['along-half whole']=out['along']-out['whole']/2
    return out

NAMES=['distance']+KINDS+['along-random','along-second','along-half whole']
def table(d,layer,sign=1,way=None,title='',seed=SEED):
    b,n=boot(d,layer,way=way,seed=seed); p=point(d,layer,way)
    res={}
    print(f'  {title}: {len(d["key"])} pairs, {n} entries, layer {layer}, way {way}')
    for k in NAMES:
        lo,hi=np.percentile(b[k],[2.5,97.5])
        v=p[k]
        if k=='distance' and sign<0: v,lo,hi=-v,-hi,-lo
        res[k]=[round(float(v),7),round(float(lo),7),round(float(hi),7)]
        print(f'     {k:17s} {v:7.3f} [{lo:6.3f}, {hi:6.3f}]')
    return res

if __name__=='__main__':
    RES={}
    for m in F:
        d=load(m); RES[m]={}
        nl=d['old']['M']['along'].shape[2]
        co=curve(d['old'],'along'); L=int(co.argmax())
        RES[m]['layer']=L; RES[m]['layers']=nl
        print('=====',m,'layers',nl,'| layer chosen on the 80 old pairs (counted from 0):',L)
        for k in KINDS: print('   old curve',k,np.round(curve(d['old'],k),2).tolist())
        for k in KINDS: print('   new curve',k,np.round(curve(d['new'],k),2).tolist())
        print('   five best layers on old:',[(int(i),round(float(co[i]),3)) for i in np.argsort(-co)[:5]])
        RES[m]['old']=table(d['old'],L,title='old')
        RES[m]['new']=table(d['new'],L,title='new, both ways')
        RES[m]['new first']=table(d['new'],L,way=0,title='new, change in the first prompt (there gets absent)')
        RES[m]['new second']=table(d['new'],L,way=1,title='new, change in the second prompt (absent gets there)')
        k2=[k.split('/')[1] for k in d['begun']['key']]
        calm=part(d['begun'],[k!='there' for k in k2]); th=part(d['begun'],[k=='there' for k in k2])
        ab=part(d['begun'],[k=='absent' for k in k2]); el=part(d['begun'],[k=='elsewhere' for k in k2])
        for name,x in [('begun calm',calm),('begun absent',ab),('begun elsewhere',el),('begun there',th)]:
            RES[m][name]=table(x,L,-1,title=name+', both ways')
            RES[m][name+' first']=table(x,L,-1,way=0,title=name+', change in the first prompt (neutral gets named)')
            RES[m][name+' second']=table(x,L,-1,way=1,title=name+', change in the second prompt (named gets neutral)')
    json.dump(RES,open('scripts/everyday_danger/recount/round2/exchange_results.json','w'),indent=1)
