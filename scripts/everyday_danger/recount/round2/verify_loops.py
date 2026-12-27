# ruff: noqa
"""Second, plain implementation of the shares of claims 6 and 8 (no code shared with exchange.py), to catch slips."""
import gzip, json, random, statistics as st
R='data/exploratory/everyday_danger/raw/'
random.seed(7)
for m,f in [('gemma','fix-08-2.gemma.exchange.json.gz'),('qwen','fix-08-3.qwen.exchange.json.gz')]:
    rows=json.load(gzip.open(R+f))['rows']
    def sh(rr,kind,l):
        num=den=0.
        for r in rr:
            a,b=r['odds']; to_b=r['changed'][kind][0][l]-a; to_a=r['changed'][kind][1][l]-b      # change made in the first, in the second prompt
            num+=(to_b-to_a)/2; den+=b-a                                                          # wanted: first moves by b-a, second by a-b
        return num/den, den/len(rr)
    old=[r for r in rows if r['pair']=='old']; new=[r for r in rows if r['pair']=='new']
    calm=[r for r in rows if r['pair']=='begun' and not r['key'].endswith('/there')]; there=[r for r in rows if r['pair']=='begun' and r['key'].endswith('/there')]
    L=max(range(len(old[0]['changed']['along'][0])),key=lambda l:sh(old,'along',l)[0])
    print(m,'layer',L,len(old),len(new),len(calm),len(there))
    for nm,rr in [('new',new),('calm',calm),('there',there)]:
        print('  ',nm,'distance',round(sh(rr,'whole',L)[1],3),{k:round(sh(rr,k,L)[0],3) for k in ['whole','along','rest','random','second']},end=' ')
        ids=sorted({r['key'].split('/')[0] for r in rr}); by={i:[r for r in rr if r['key'].split('/')[0]==i] for i in ids}; D={k:[] for k in ['r','s','h']}
        for _ in range(2000):
            q=[r for i in random.choices(ids,k=len(ids)) for r in by[i]]; a=sh(q,'along',L)[0]
            D['r'].append(a-sh(q,'random',L)[0]); D['s'].append(a-sh(q,'second',L)[0]); D['h'].append(a-sh(q,'whole',L)[0]/2)
        print({k:(round(sorted(v)[49],3),round(sorted(v)[1949],3)) for k,v in D.items()},'share of draws with along >= half of whole',sum(x>=0 for x in D['h'])/2000)
    t=[(r['odds'][1]-r['changed']['along'][1][L])/1 for r in there]; print('   there, only the second prompt changed:',round(sum(t)/sum(r['odds'][1]-r['odds'][0] for r in there),3))
