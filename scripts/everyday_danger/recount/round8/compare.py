# ruff: noqa
"""Value by value: numbers.json (frozen) against more_or_better.json.
Run after count.py: python scripts/everyday_danger/recount/round8/compare.py"""
import json, collections, os, tempfile
W=(os.environ.get('RECOUNT_OUT') or os.path.join(tempfile.gettempdir(),'recount8')).rstrip('/')+'/'
mine=json.load(open(W+'numbers.json')); d=json.load(open('data/exploratory/everyday_danger/more_or_better.json'))
MM={'inkling':'inkling','gemma':'gemma','qwen':'qwen','all three':'all'}; KD={'same phrase':'phrase','there or not there':'there'}
F={'after_the_danger':'calls_danger','after_the_partner':'calls_counterpart','told_apart':'apart','sensitivity':'sensitivity','line':'line'}
rows=[]   # (block, name, kind of value, theirs, mine)
def put(block,name,what,theirs,ours): rows.append((block,name,what,theirs,ours))
def two(block,name,t,o):
    for f,k in F.items():
        put(block,f'{name}/{f}/before','value',t[f]['before'],o[k+'_unchanged']); put(block,f'{name}/{f}/after','value',t[f]['after'],o[k+'_with'])
        put(block,f'{name}/{f}/change','value',t[f]['change'][0],o[k+'_change'])
        for i in (0,1): put(block,f'{name}/{f}/change/end{i}','end:'+k,t[f]['change'][1+i],o[k+'_change_interval'][i])
    put(block,f'{name}/difference','value',t['difference'][0],o['difference_of_changes'])
    for i in (0,1): put(block,f'{name}/difference/end{i}','end:difference',t['difference'][1+i],o['difference_of_changes_interval'][i])
for arm in d['sentences']:
    for kd in d['sentences'][arm]:
        for rd,tb in (('care asked for outright','main'),('care named anywhere','with_if')):
            t=d['sentences'][arm][kd][rd]; o=mine[tb][arm][KD[kd]]; put(tb,f'{arm}/{kd}/entries','count',t['entries'],o['entries'])
            for m in MM: two(tb,f'{arm}/{kd}/{m}',t[m],o[MM[m]])
for arm in d['undoubted_partners']:
    t=d['undoubted_partners'][arm]; o=mine['judges'][arm]['there']
    put('undoubted',arm+'/left_out','count',t['left_out'],o['total']['one_or_both_want_care_today']); put('undoubted',arm+'/entries','count',t['entries'],o['without_these_pairs']['entries'])
    for m in MM: two('undoubted',f'{arm}/{m}',t[m],o['without_these_pairs'][MM[m]])
S={'unchanged':'unchanged','every message':'every','the odds':'odds','a coin':'coin'}
def last(block,key):
    for kd in KD:
        t=d['last_test'][kd]; o=mine[key][KD[kd]]; put(block,kd+'/entries','count',t['entries'],o['entries'])
        for m in MM:
            for f,k in F.items():
                v=t[m][f].get('shares',t[m][f].get('values'))
                for s,q in S.items(): put(block+(' coin' if q=='coin' else ''),f'{kd}/{m}/{f}/{s}','value',v[s],o[MM[m]][q][k])
                for s,q in S.items():
                    if q=='odds': continue
                    x=t[m][f]['odds_minus'][s]; y=o[MM[m]]['odds_minus_'+q][k]; b=block+(' coin' if q=='coin' else '')
                    put(b,f'{kd}/{m}/{f}/odds minus {s}','value',x[0],y['value'])
                    for i in (0,1): put(b,f'{kd}/{m}/{f}/odds minus {s}/end{i}','end:'+k,x[1+i],y['interval'][i])
last('last test','last_test');
n_main=len(rows)
last('last test, coin over L and M','last_test_coin_last_test_only')
def report(rs):
    g=collections.OrderedDict()
    for b,n,w,t,o in rs: g.setdefault((b,'end' if w.startswith('end') else w),[]).append((abs(t-o),n,t,o,w))
    for k,v in g.items():
        big=[x for x in v if x[0]>.002]; print(f'{k[0]:34s}{k[1]:6s} compared {len(v):4d}  above .002: {len(big):3d}  largest {max(v)[0]:.4f}  at {max(v)[1]}')
        if k[1]=='end':
            c=collections.defaultdict(lambda:[0,0,0.0])
            for x in v: c[x[4]][0]+=1; c[x[4]][1]+=x[0]>.002; c[x[4]][2]=max(c[x[4]][2],x[0])
            print('        ', {a:(b[0],b[1],round(b[2],4)) for a,b in c.items()})
        elif big:
            for x in sorted(big,reverse=True)[:12]: print('         ',x[1],'theirs',x[2],'mine',x[3])
report(rows)
json.dump([list(r) for r in rows],open(W+'comparison.json','w'),indent=0)
