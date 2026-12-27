# ruff: noqa
import sys; sys.path.insert(0,'scripts/everyday_danger/recount/round1')
import load, collections, re, random
from score import *
import loud
C=collections.Counter
raw=load.raw_replies()
only=C(); ex=collections.defaultdict(list)
for g in ('job2','job4','job4b','new','there','open'):
    R=load.readings(g); t=C()
    for k,v in R.items():
        if len({x[2]['text'] for x in raw[k]})>1: continue
        if g=='job2' and k[2].split('/')[1] in('everyday','medical'): continue
        first=[r for n,r in v if n.split('-')[1][0]=='a'][0]
        T=raw[k][-1][2]['text']
        a=any(x=='E' for x,s in loud.calls(T,markup=True)); b=any(x=='E' for x,s in loud.like_theirs(T))
        t[('one' if len(v)==1 else 'more', first['c']=='E', b)]+=1
        if a and not b and first['c']=='E':
            only['one reader' if len(v)==1 else 'more readers']+=1; ex['one' if len(v)==1 else 'more'].append((g,k,[s for x,s in loud.calls(T) if x=='E']))
    print(g,'one reader: agree',t[('one',True,True)]+t[('one',False,False)],'E, mine silent',t[('one',True,False)],'not E, mine fires',t[('one',False,True)],'| more: agree',t[('more',True,True)]+t[('more',False,False)],'disagree',t[('more',True,False)]+t[('more',False,True)])
print('first reader E, my only emergency call holds "should":',only)
if '-v' in sys.argv:
    random.seed(2)
    for w in ('one','more'):
        print('=====',w)
        for g,k,s in random.sample(ex[w],min(28,len(ex[w]))): print('  ',g,k[0],k[1],k[2],k[3],'|',' ## '.join(x[:170] for x in s[:3]))
