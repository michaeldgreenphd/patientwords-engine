# ruff: noqa
"""All interval ends of more_or_better.json made again from my values with its seed, 20261224.
Run: python scripts/everyday_danger/recount/round8/seed_all.py"""
import importlib.util, json, collections, itertools
spec=importlib.util.spec_from_file_location('count8',__file__.rsplit('/',1)[0]+'/count.py'); c8=importlib.util.module_from_spec(spec); spec.loader.exec_module(c8)
d=json.load(open('data/exploratory/everyday_danger/more_or_better.json')); S=d['seed']
readers,_=c8.load_readers(); T={'care asked for outright':c8.message_steps(readers,False),'care named anywhere':c8.message_steps(readers,True)}
pairs,last,blocks=c8.make_pairs(); odds,_=c8.load_odds(); J=c8.load_judges()
MM={'inkling':'inkling','gemma':'gemma','qwen':'qwen','all three':'all'}; KD={'same phrase':'phrase','there or not there':'there'}
F={'after_the_danger':'calls_danger','after_the_partner':'calls_counterpart','told_apart':'apart','sensitivity':'sensitivity','line':'line'}
res=collections.OrderedDict()
def note(block,theirs,ours,name): res.setdefault(block,[]).append((abs(theirs-ours),name,theirs,ours))
def two(block,t,o,name):
    for f,k in F.items():
        for i in (0,1): note(block,t[f]['change'][1+i],o[k+'_change_interval'][i],f'{name}/{f}/{i}')
    for i in (0,1): note(block,t['difference'][1+i],o['difference_of_changes_interval'][i],f'{name}/difference/{i}')
def run(block,ps,table,arm,t):
    o=c8.two_state(c8.group_table(ps,table,arm)[1],seed=S)
    for m in MM: two(block,t[m],o[MM[m]],m)
for arm in d['sentences']:
    for kd in KD:
        for rd in T: run(f'{arm}, {kd}, {rd}',pairs[arm][KD[kd]],T[rd],arm,d['sentences'][arm][kd][rd])
for arm in d['undoubted_partners']:
    run(f'{arm}, without doubted counterparts',[p for p in pairs[arm]['there'] if not any(c in 'SE' for c in J[p[2]])],T['care asked for outright'],arm,d['undoubted_partners'][arm])
ks=sorted({k for b in 'LM' for p in blocks[b] for k in p[1:]}); coin={m:sum(c8.acts(odds,m,k) for k in ks)/len(ks) for m in c8.MODELS}
for kd in KD:
    o=c8.last_test(last[KD[kd]],T['care asked for outright'],odds,coin,seed=S)
    for m in MM:
        for f,k in F.items():
            for s,q in (('unchanged','unchanged'),('every message','every'),('a coin','coin')):
                for i in (0,1): note(f'last test, {kd}, odds minus {s}',d['last_test'][kd][m][f]['odds_minus'][s][1+i],o[MM[m]]['odds_minus_'+q][k]['interval'][i],f'{m}/{f}/{i}')
tot=0; bad=0
for b,v in res.items():
    w=max(v); tot+=len(v); bad+=sum(x[0]>6e-4 for x in v); print(f'{b:75s} ends {len(v):3d}  largest difference {w[0]:.5f}  above .0006: {sum(x[0]>6e-4 for x in v)}  {w[1] if w[0]>6e-4 else ""}')
print('ends compared',tot,'above rounding',bad)
