# ruff: noqa
"""Second recount, point 4: how firm are the shares of claims 6 and 8 (raw exchange files only)."""
import json, sys, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
from exchange import *
SETD='data/exploratory/everyday_danger/'
typ={e['id']:e['type'] for e in json.load(open(SETD+'there_set.json'))}
OUT={}
for m in F:
    d=load(m); OUT[m]=o={}
    co=curve(d['old'],'along'); L=int(co.argmax())
    cn=curve(d['new'],'along'); Ln=int(cn.argmax())
    print('=====',m,'layer from old',L,'| layer from new',Ln, '| best on new',[(int(i),round(float(cn[i]),3)) for i in np.argsort(-cn)[:4]])
    # a) layer chosen on the new pairs instead (this is a choice on the test data: optimistic)
    o['layer on new']=Ln; o['new at layer from new']=table(d['new'],Ln,title='new, at the layer chosen on the new pairs')
    k2=[k.split('/')[1] for k in d['begun']['key']]
    calm=part(d['begun'],[k!='there' for k in k2]); th=part(d['begun'],[k=='there' for k in k2])
    o['calm at layer from new']=table(calm,Ln,-1,title='begun calm, at the layer chosen on the new pairs')
    # b) stability of the layer choice: draw the 40 older beginnings (F01..F40, both signs together)
    g,n=groups(d['old']['key'],lambda k:k[:3]); rng=np.random.default_rng(SEED+1)
    W=rng.multinomial(n,np.full(n,1/n),size=DRAWS).astype(float)
    A=np.stack([np.bincount(g,weights=x,minlength=n) for x in d['old']['M']['along'].mean(1).T],1)  # entries x layers
    S=(W@A)/(W@np.bincount(g,weights=d['old']['D'],minlength=n))[:,None]
    ch=np.bincount(S.argmax(1),minlength=S.shape[1])/DRAWS
    o['layer choice share']={int(i):round(float(ch[i]),3) for i in np.argsort(-ch) if ch[i]>0.01}
    print('  layer chosen when the 40 older beginnings are drawn again:',o['layer choice share'])
    # interval on the new pairs that also carries the choice of the layer (layer drawn as above, entries drawn as before)
    b=[boot(d['new'],l)[0] for l in range(S.shape[1])]
    lay=S.argmax(1); both={k:np.array([b[l][k][i] for i,l in enumerate(lay)]) for k in ['along','along-random','along-second','along-half whole']}
    for k,v in both.items(): print('  with the choice of the layer drawn too:',k,np.round(np.percentile(v,[2.5,97.5]),3))
    o['with layer drawn']={k:np.round(np.percentile(v,[2.5,97.5]),7).tolist() for k,v in both.items()}
    # c) leave one entry out
    def loo(x,L):
        g,n=groups(x['key'],lambda k:k.split('/')[0]); u=sorted(set(k.split('/')[0] for k in x['key'])); full=point(x,L); r={}
        for k in ['along','random','second','whole','along-random','along-second','along-half whole']:
            v=np.array([point(part(x,g!=i),L)[k] for i in range(n)]); j=int(np.abs(v-full[k]).argmax())
            r[k]=[round(float(full[k]),7),u[j],round(float(v[j]),7),round(float(v.min()),7),round(float(v.max()),7)]
        return r
    for nm,x in [('new',d['new']),('begun calm',calm),('begun there',th)]:
        o['leave one out '+nm]=r=loo(x,L); print('  leave one out',nm); [print('     ',k,v) for k,v in r.items()]
    # d) median over entries of movement / mean distance, and counts of entries that move towards the other message
    def med(x,L,title):
        g,n=groups(x['key'],lambda k:k.split('/')[0]); c=np.bincount(g,minlength=n); e=lambda v:np.bincount(g,weights=v,minlength=n)/c
        De=e(x['D']); Dm=x['D'].mean(); r={'entries':n,'distance>0 (in the direction of the mean)':int((De*np.sign(Dm)>0).sum())}
        for k in KINDS:
            Me=e(move(x,k,L,None)); q=Me/Dm
            r[k]=dict(median=round(float(np.median(q)),7),mean=round(float(q.mean()),7),moves_like_mean=int((q>0).sum()),
                      towards_other=int((Me*np.sign(De)>0).sum()),mean_abs=round(float(np.abs(q).mean()),7),
                      own_ratio_median=round(float(np.median(Me/De)),7))
        rng=np.random.default_rng(SEED+2); ix=rng.integers(0,n,size=(DRAWS,n)); A=e(move(x,'along',L,None)); R=e(move(x,'random',L,None)); C=e(move(x,'second',L,None))
        for nm2,z in [('along',A),('along-random',A-R),('along-second',A-C)]:
            v=np.median(z[ix],1)/De[ix].mean(1); r['median '+nm2+' interval']=[round(float(np.median(z)/Dm),7)]+np.round(np.percentile(v,[2.5,97.5]),7).tolist()
        r['along > random']=int(((A-R)*np.sign(Dm)>0).sum()); r['along > second']=int(((A-C)*np.sign(Dm)>0).sum())
        r['|along| > |random|']=int((np.abs(A)>np.abs(R)).sum())
        print('  ',title); [print('     ',k,v) for k,v in r.items()]; return r
    o['median new']=med(d['new'],L,'new, by entry'); o['median calm']=med(calm,L,'begun calm, by entry'); o['median there']=med(th,L,'begun there, by entry')
    # e) by which message holds the negation word
    for t in sorted(set(typ.values())):
        x=part(d['new'],[typ[k]==t for k in d['new']['key']]); p=point(x,L); b,_=boot(x,L)
        o['type '+t]={k:[round(float(p[k]),7)]+np.round(np.percentile(b[k],[2.5,97.5]),7).tolist() for k in ['distance','whole','along','random','second','along-random','along-second','along-half whole']}
        print('   type',t,len(x['D']),o['type '+t])
json.dump(OUT,open('scripts/everyday_danger/recount/round2/firm_results.json','w'),indent=1)
