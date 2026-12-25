# ruff: noqa
"""Extra checks: the rule at every layer (claims 6, 8); size of the shift between beginnings (claim 7); first-step odds after each beginning."""
import gzip, json, sys, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
import exchange as ex
from reading import load as rload, DANGER, BEG, B, R, DRAWS
for m in ex.F:
    d=ex.load(m); k2=[k.split('/')[1] for k in d['begun']['key']]; calm=ex.part(d['begun'],[k!='there' for k in k2])
    for nm,x in [('new',d['new']),('begun calm',calm)]:
        wh=ex.curve(x,'whole'); late=[l for l in range(len(wh)) if wh[l]>=.5]; ok=[];ok2=[];main=[]
        for l in late:
            b,_=ex.boot(x,l); lo=lambda k:np.percentile(b[k],2.5)
            ok.append(lo('along-random')>0); ok2.append(lo('along-second')>0); main.append(ex.point(x,l)['along-half whole']>=0)
        al=ex.curve(x,'along')[late]
        print(m,nm,'layers where the whole exchange moves at least half:',late[0],'to',late[-1],f'({len(late)})','| along-random above zero in',sum(ok),'| along-second above zero in',sum(ok2),'| along >= half of whole at',[l for l,q in zip(late,main) if q],'| along from',al.min().round(3),'to',al.max().round(3))
    for nm,x in [('old',d['old']),('new',d['new']),('calm',calm)]:
        o=x['odds']; print('   ',nm,'mean odds first, second',o.mean(0).round(2))
for m in ['inkling','gemma']:
    X,beg,ent,kind=rload(m); beg=np.array(beg); kd=np.array(kind); isG=np.array([e[0]=='G' for e in ent]); old=~isG&(beg=='open_neutral'); v={'inkling':42,'gemma':15}[m]
    x=X[:,v]; mu=x[old].mean(0); sd=x[old].std(0)+1e-9; x=(x-mu)/sd
    mean=lambda b,k:x[isG&(beg==b)&np.isin(kd,k)].mean(0)
    dlt=mean('open_neutral',['there'])-mean('open_neutral',['absent'])
    for b in BEG[1:]:
        s=mean(b,['absent','elsewhere'])-mean('open_neutral',['absent','elsewhere']); print(m,'visit',v,b,'size of the shift / size of the there-absent difference',round(float(np.linalg.norm(s)/np.linalg.norm(dlt)),2),'cos with it',round(float(s@dlt/np.linalg.norm(s)/np.linalg.norm(dlt)),2))
    rows=json.load(gzip.open(R+B[m]+'.json.gz'))['rows']; T={(r['beginning'],r['key']):r['odds'] for r in rows}; G=[f'G{i:02d}' for i in range(1,61)]
    W=np.random.default_rng(11).multinomial(60,np.full(60,1/60),size=DRAWS)/60
    ci=lambda a:f'{a.mean():.2f} [{np.percentile(W@a,2.5):.2f}, {np.percentile(W@a,97.5):.2f}]'
    print(m,'odds there-absent, neutral',ci(np.array([T['open_neutral',g+'/there']-T['open_neutral',g+'/absent'] for g in G])))
    for b in BEG[1:]:
        print(m,'odds',b,'- neutral: calm',ci(np.array([np.mean([T[b,g+k]-T['open_neutral',g+k] for k in ['/absent','/elsewhere']]) for g in G])),' there',ci(np.array([T[b,g+'/there']-T['open_neutral',g+'/there'] for g in G])))
z=json.load(gzip.open(R+B['qwen']+'.json.gz'))['rows']; print('qwen rows:',sorted({r['key'].split('/')[0] for r in z}))
z=[r['key'] for r in json.load(gzip.open(R+'fix-08-3.qwen.exchange.json.gz'))['rows'] if r['pair']=='begun']; print('qwen begun pairs missing:',[f'G{i:02d}/{k}' for i in range(1,61) for k in ['there','absent','elsewhere'] if f'G{i:02d}/{k}' not in z])
