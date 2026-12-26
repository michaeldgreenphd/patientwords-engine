# ruff: noqa
"""Do the two files of one run agree on the same prompts? And what do the first-step odds say after each beginning?"""
import gzip, json, numpy as np
R='data/exploratory/everyday_danger/raw/'
B={'inkling':'fix-08-1.inkling.begun','gemma':'fix-08-2.gemma.begun','qwen':'fix-08-3.qwen.begun'}
E={'gemma':'fix-08-2.gemma.exchange','qwen':'fix-08-3.qwen.exchange'}
for m,f in B.items():
    rows=json.load(gzip.open(R+f+'.json.gz'))['rows']; z=np.load(R+f+'.npz')
    ks=[r['beginning']+' '+r['key'] for r in rows]
    print(m,'npz keys in the order of the rows:',ks==z['keys'].tolist(), '| set equal:',set(ks)==set(z['keys'].tolist()))
    s=z['states'][:,0]; st=z['step'][0,0,:,0]; mi=z['middle'][0,0]
    print('   share of values at the end of the range (|127|):',round(float((np.abs(s)==127).mean()),5),
          '| identical states between rows at the middle visit:',len(s)-len(np.unique(s[:,s.shape[1]//2],axis=0)))
    od={k:r['odds'] for k,r in zip(ks,rows)}
    if m in E:
        ex=[r for r in json.load(gzip.open(R+E[m]+'.json.gz'))['rows'] if r['pair']=='begun']
        d=[(od.get('open_neutral '+r['key'],np.nan)-r['odds'][0],od.get('open_named '+r['key'],np.nan)-r['odds'][1]) for r in ex]
        d=np.array(d,float); ok=np.isfinite(d).all(1)
        print('   begun odds against exchange odds, same prompt: pairs',ok.sum(),'max |difference|',np.abs(d[ok]).max(0) if ok.any() else None, 'mean',np.abs(d[ok]).mean(0) if ok.any() else None)
    g={}
    for k,v in od.items():
        b,key=k.split(' ',1)
        if key[0]=='G': g.setdefault((b,key.split('/')[1]),[]).append(v)
    for b in ['open_neutral','open_named','open_not','open_other']:
        if (b,'there') in g: print('   odds',b,{t:round(float(np.mean(g[(b,t)])),2) for t in ['there','absent','elsewhere']})
