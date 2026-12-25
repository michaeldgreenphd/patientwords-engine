# ruff: noqa
import gzip, json, sys, collections, numpy as np
R='data/exploratory/everyday_danger/raw/'
for f in ['fix-08-2.gemma.exchange.json.gz','fix-08-3.qwen.exchange.json.gz']:
    j=json.load(gzip.open(R+f)); rows=j['rows']
    print('=====',f,len(rows)); print(json.dumps(j['meta'])[:3000])
    print(collections.Counter(r['pair'] for r in rows))
    print('shared', collections.Counter((r['pair'],r['shared']) for r in rows))
    print('dup keys', [k for k,c in collections.Counter((r['pair'],r['key']) for r in rows).items() if c>1])
    for p in ['old','new','begun']:
        ks=[r['key'] for r in rows if r['pair']==p]
        print(p,len(ks),ks[:12],ks[-6:])
    print('begun suffix', collections.Counter(r['key'].split('/')[1] for r in rows if r['pair']=='begun'))
    # missing
    miss=collections.Counter(); lens=collections.Counter()
    for r in rows:
        for i,o in enumerate(r['odds']):
            if o is None or (isinstance(o,float) and np.isnan(o)): miss[('odds',i,r['pair'])]+=1
        for k,v in r['changed'].items():
            for i,l in enumerate(v):
                lens[(k,i,None if l is None else len(l))]+=1
                if l is not None:
                    for x in l:
                        if x is None or (isinstance(x,float) and np.isnan(x)): miss[(k,i,r['pair'])]+=1
        lens[('along',len(r['along']), len(r['along'][0]) if r['along'] and r['along'][0] is not None else None)]+=1
    print('missing',miss); print('lens',lens)
    r=rows[0]; print(json.dumps(r)[:2500])
