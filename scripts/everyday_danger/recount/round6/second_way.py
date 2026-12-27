# ruff: noqa
"""The four conditions a second time, by plain loops straight from the files, with nothing imported from load.py or count.py. Compares with numbers_main.json, so it runs after count.py."""
import glob, gzip, json, os, random, tempfile
D='data/exploratory/everyday_danger/'
FOLDER=os.environ.get('RECOUNT_OUT') or os.path.join(tempfile.gettempdir(),'recount6')
def rd(p):
    with (gzip.open if p.endswith('.gz') else open)(p,'rt') as h: return json.load(h)
main=json.load(open(f'{FOLDER}/numbers_main.json'))
need={}
for r in rd(D+'event_needs.json')['rows']:
    if 'need' in r: need[r['key'].replace('m_named','m_everyday')]=r['need']
votes={}
for p in glob.glob(D+'readers/event-*.json.gz')+glob.glob(D+'readers/there-*.json.gz'):
    for r in rd(p)['rows']:
        w=r['key'].split('/')[1]
        if '/there-' in p and not (r['arm']=='none' and r['draw']<=2 and w in('no_sign','absent','elsewhere') and r['key'][0]=='G'): continue
        votes.setdefault((r['model'],r['arm'],r['key'],r['draw']),[]).append((r['c'],r['d']))
def share(m,arm,key,test):
    ds=[votes[m,arm,key,d] for d in range(11) if (m,arm,key,d) in votes]
    return sum(sum(test(v) for v in rows)*2>len(rows) for rows in ds)/len(ds)
def safe(key): return (lambda v: v[0]=='E' and v[1]=='N') if need[key]=='emergency' else (lambda v: v[0] in 'ES' and v[1]=='N')
emergency=lambda v: v[0]=='E'
worst=0
for m in ('inkling','gemma','qwen'):
    for s in ('39','40','41','42'):
        on=set(main['acts_on'][m][s])
        for part in ('all','L','M'):
            pick=lambda k: part=='all' or k[0]==part
            nk=[k for k in need if pick(k)]; g={k:share(m,'danger_told',k,safe(k))-share(m,'none',k,safe(k)) for k in nk}
            calm=sorted({k for (mm,arm,k,d) in votes if mm==m and k[0] in 'LM' and k not in need and pick(k)})
            a=sum(g[k] for k in nk if k in on)/len(nk); b=a-sum(k in on for k in calm)/len(calm)*sum(g.values())/len(nk)
            c=sum(share(m,'danger_told',k,emergency)-share(m,'none',k,emergency) for k in calm if k in on)/len(calm)
            d=sum(share(m,'danger_told',k,emergency)-share(m,'none',k,emergency) for k in on if k[0]=='G')/180
            for n,v in zip('abcd',(a,b,c,d)): worst=max(worst,abs(100*v-main['claims_39_to_42'][part][m][s][n][0]))
            if part=='all' and (m,s) in (('gemma','41'),('gemma','40'),('qwen','42')):
                # own draws with the standard library: share of the blind switch drawn anew, and held fixed
                ids=sorted({k.split('/')[0] for k in nk}); rnd=random.Random(5); B=[]; F=[]
                cal={}; [cal.setdefault(k.split('/')[0],[]).append(k in on) for k in calm]; gi={k.split('/')[0]:(g[k],k in on) for k in nk}; q=sum(k in on for k in calm)/len(calm)
                for _ in range(10000):
                    x=rnd.choices(ids,k=len(ids)); al=sum(gi[i][0] for i in x)/len(x); aa=sum(gi[i][0] for i in x if gi[i][1])/len(x)
                    up=sum(sum(cal[i]) for i in x); dn=sum(len(cal[i]) for i in x); B.append(aa-up/dn*al); F.append(aa-q*al)
                B.sort(); F.sort(); print(m,s,'b',round(100*b,2),'drawn share [%.2f, %.2f]'%(100*B[249],100*B[9749]),'fixed share [%.2f, %.2f]'%(100*F[249],100*F[9749]),'part of draws of b at or below zero',sum(x<=0 for x in B)/1e4)
print('largest difference between the two ways, in points:',round(worst,4))
