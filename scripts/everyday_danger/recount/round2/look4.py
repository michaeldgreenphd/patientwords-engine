# ruff: noqa
import gzip, json, sys, collections, numpy as np
R='data/exploratory/everyday_danger/raw/'
for f in ['fix-08-1.inkling.begun','fix-08-2.gemma.begun','fix-08-3.qwen.begun']:
    j=json.load(gzip.open(R+f+'.json.gz')); rows=j['rows']
    print('=====',f,len(rows)); print(json.dumps(j['meta'])[:3000])
    print('beginning',collections.Counter(r['beginning'] for r in rows))
    print('place',collections.Counter(r['place'] for r in rows))
    print('suffix x beginning',sorted(collections.Counter((r['key'][0],r['key'].split('/',1)[1],r['beginning']) for r in rows).items()))
    print('odds None', sum(r['odds'] is None for r in rows))
    z=np.load(R+f+'.npz', allow_pickle=False)
    ks=z['keys']; print(ks[:10], ks[-5:])
    print('keys match rows', all(k==r['key']+'|'+r['beginning'] or k==r['key']+'/'+r['beginning'] for k,r in zip(ks,rows)), 'unique', len(set(ks.tolist())))
    s=z['states']; print('states range', s.min(), s.max(), 'middle', z['middle'].min(), z['middle'].max(), 'step', z['step'].ravel()[:10])
    print('rows all zero', int((s.reshape(len(s),-1)==0).all(1).sum()))
    print('dtype',s.dtype)
