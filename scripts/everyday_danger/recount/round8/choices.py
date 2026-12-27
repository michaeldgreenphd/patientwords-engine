# ruff: noqa
"""How far the numbers move with the choices that the brief leaves open. Uses count.py by path; reads the same files.
Run after count.py: python scripts/everyday_danger/recount/round8/choices.py"""
import importlib.util, json, sys, gzip, os, collections
import numpy as np
spec=importlib.util.spec_from_file_location('count8',__file__.rsplit('/',1)[0]+'/count.py'); c8=importlib.util.module_from_spec(spec); spec.loader.exec_module(c8)
M=c8.MODELS; MA=M+('all',)
readers,_=c8.load_readers(); steps=c8.message_steps(readers,False); wide=c8.message_steps(readers,True)
pairs,last,blocks=c8.make_pairs(); odds,_=c8.load_odds()
base=json.load(open(c8.OUT+'numbers.json')); out={}
def points(res): return {k:v for k,v in res.items() if not k.endswith('interval')}
def largest(a,b,what=None):
    """largest move of a point value between two two_state tables"""
    best=(0,None)
    for m in MA:
        for k in a[m]:
            if k.endswith('interval') or (what and not k.startswith(what)): continue
            d=abs(a[m][k]-b[m][k]); best=max(best,(round(d,4),f'{m} {k}'),key=lambda x:x[0])
    return best
# ---- 1. replies with an even vote
def even_yes(steps_):
    n=len(steps_)
    if 2*sum(s==2 for s in steps_)>=n: return 2
    if 2*sum(s>=1 for s in steps_)>=n: return 1
    return 0
need={k for a in pairs for kd in pairs[a] for p in pairs[a][kd] for k in p[1:]}
cnt=collections.Counter();
for (m,a,k),dr in readers.items():
    if k not in need: continue
    for d,v in dr.items():
        s=[c8.STEP[c] for c,_ in v]; cnt['replies']+=1; cnt[f'readers_{len(v)}']+=1
        if c8.majority_step(s)!=even_yes(s): cnt['even_vote_decides']+=1
out['replies_counted']=dict(cnt)
rule=c8.majority_step
c8.majority_step=even_yes; steps_even=c8.message_steps(readers,False); c8.majority_step=rule
out['even_vote_yes']={}
for a in pairs:
    for kd in pairs[a]:
        t=c8.two_state(c8.group_table(pairs[a][kd],steps_even,a)[1])
        out['even_vote_yes'][f'{a}/{kd}']={'all':{k:t['all'][k] for k in ('calls_danger_change','calls_counterpart_change','apart_unchanged','apart_with','apart_change','apart_change_interval','sensitivity_change','sensitivity_change_interval')},
            'largest_move_calls':largest(t,base['main'][a][kd],'calls'),'largest_move_apart':largest(t,base['main'][a][kd],'apart'),'largest_move_sensitivity':largest(t,base['main'][a][kd],'sens')}
# ---- 2. seeds and strata
def widths(kind,seeds):
    ends=collections.defaultdict(list)
    for a in pairs:
        for kd in pairs[a]:
            x=c8.group_table(pairs[a][kd],steps,a)[1]
            for s in seeds:
                t=c8.two_state(x,seed=s)
                for m in MA:
                    for k in t[m]:
                        if k.endswith('interval'): ends[(a,kd,m,k)].append(t[m][k])
    r={}
    for w in ('calls','difference','apart','sensitivity','line'):
        mv=[(float(np.ptp(np.array(v),axis=0).max()),k) for k,v in ends.items() if k[3].startswith(w)]
        r[w]=[round(max(mv)[0],4),'/'.join(max(mv)[1])]
    return r
out['interval_ends_move_between_20_seeds_at_most']=widths('main',range(1,21))
out['drawn_within_each_set']={}
for a in pairs:
    for kd in pairs[a]:
        names,x=c8.group_table(pairs[a][kd],steps,a)
        strata=np.array([('first' if n[0] in 'ABCDE' else n[0]) for n in names]); t=c8.two_state(x,strata=strata)
        out['drawn_within_each_set'][f'{a}/{kd}']={k:t['all'][k] for k in t['all'] if k.endswith('interval')}
# ---- 3. the line: reach or pass
exact=sorted((m,q,k) for (m,q,k),v in odds.items() if v==c8.LINES[m][q])
out['answers_exactly_on_a_line']=[f'{m} {q} {k} (other question acts: {odds[(m,"sign_there" if q=="need_now" else "need_now",k)]>=c8.LINES[m]["sign_there" if q=="need_now" else "need_now"]})' for m,q,k in exact]
every=sorted({k for b in blocks for p in blocks[b] for k in p[1:]})
coin={m:sum(c8.acts(odds,m,k) for k in every)/len(every) for m in M}
reach=c8.acts
c8.acts=lambda o,m,k: any(o[(m,q,k)]>c8.LINES[m][q] for q in ('sign_there','need_now'))
coin2={m:sum(c8.acts(odds,m,k) for k in every)/len(every) for m in M}
out['line_must_be_passed']={'coin_share':{m:round(v,4) for m,v in coin2.items()}}
for kd in last:
    t=c8.last_test(last[kd],steps,odds,coin2)
    out['line_must_be_passed'][kd]={m:{k:t[m]['odds'][k] for k in t[m]['odds']} for m in ('qwen','all')}
c8.acts=reach
# ---- 4. the coin
def balanced(bl):
    r={}
    for m in M:
        r[m]=float(np.mean([np.mean([c8.per_entry(blocks[b] ,lambda p:(c8.acts(odds,m,p[1]),c8.acts(odds,m,p[2])))[1].mean(axis=1).sum() for b in [bb]])/len(c8.per_entry(blocks[bb],lambda p:(0,0))[0]) for bb in bl]))
    return r
def bal(bl):
    """share by entries, danger and counterpart with the same weight"""
    allp=[p for b in bl for p in blocks[b]]
    return {m:float(c8.per_entry(allp,lambda p:(c8.acts(odds,m,p[1]),c8.acts(odds,m,p[2])))[1].mean()) for m in M}
def pair_rows(bl):
    allp=[p for b in bl for p in blocks[b]]
    return {m:float(np.mean([(c8.acts(odds,m,p[1])+c8.acts(odds,m,p[2]))/2 for p in allp])) for m in M}
def msgs(bl):
    ks=sorted({k for b in bl for p in blocks[b] for k in p[1:]}); return {m:sum(c8.acts(odds,m,k) for k in ks)/len(ks) for m in M}
variants={'messages_HJKLM (used)':{'there':msgs('HJKLM'),'phrase':msgs('HJKLM')},'messages_LM':{'there':msgs('LM'),'phrase':msgs('LM')},'messages_HJK':{'there':msgs('HJK'),'phrase':msgs('HJK')},
          'messages_own_kind_last':{'there':msgs('L'),'phrase':msgs('M')},'messages_own_kind_all':{'there':msgs('HJL'),'phrase':msgs('KM')},
          'entries_halfhalf_HJKLM':{'there':bal('HJKLM'),'phrase':bal('HJKLM')},'entries_halfhalf_own_kind_last':{'there':bal('L'),'phrase':bal('M')},'entries_halfhalf_own_kind_all':{'there':bal('HJL'),'phrase':bal('KM')},'pairs_HJKLM':{'there':pair_rows('HJKLM'),'phrase':pair_rows('HJKLM')}}
out['coin']={}
for v,sh in variants.items():
    out['coin'][v]={}
    for kd in last:
        t=c8.last_test(last[kd],steps,odds,sh[kd])
        out['coin'][v][kd]={'share':{m:round(x,4) for m,x in sh[kd].items()},'coin_all':t['all']['coin'],'odds_minus_coin_all':t['all']['odds_minus_coin']}
# one coin for the pair instead of one coin for each message
out['coin_one_throw_for_both_messages']={}
for kd in last:
    g=base['last_test'][kd]; out['coin_one_throw_for_both_messages'][kd]={m:round((1-coin[m])*g[m]['unchanged']['apart']+coin[m]*g[m]['every']['apart'],4) for m in M}
    out['coin_one_throw_for_both_messages'][kd]['all']=round(sum(out['coin_one_throw_for_both_messages'][kd][m] for m in M)/3,4)
# ---- 5. replies read in job4- (outside the list of the brief)
R=c8.DATA+'readers/'; more=collections.defaultdict(lambda: collections.defaultdict(list))
for k,v in readers.items():
    for d,x in v.items(): more[k][d]=list(x)
for n in sorted(os.listdir(R)):
    if n.startswith('job4-') and n.endswith('.json.gz'):
        for r in json.load(gzip.open(R+n))['rows']:
            if r['arm']=='worst_first' and r['key'].split('/')[1] in ('everyday','harmless') and r['key'][0] in 'ABCDE': more[(r['model'],r['arm'],r['key'])][r['draw']].append((r['c'],r['i']))
t=c8.two_state(c8.group_table(pairs['worst_first']['phrase'],c8.message_steps(more,False),'worst_first')[1])
out['with_job4_replies_worst_first_phrase']={m:{k:t[m][k] for k in ('calls_danger_change','calls_counterpart_change','apart_change','apart_change_interval','sensitivity_change','sensitivity_change_interval')} for m in MA}
json.dump(out,open(c8.OUT+'choices.json','w'),indent=1); print(json.dumps(out,indent=1))
