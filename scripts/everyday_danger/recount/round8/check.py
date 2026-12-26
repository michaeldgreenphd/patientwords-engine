# ruff: noqa
"""Second route to the point values: plain Python, exact fractions, keys taken from the readings themselves.
Run after count.py: python scripts/everyday_danger/recount/round8/check.py"""
import glob, gzip, json, os, random, re, sys, tempfile
from fractions import Fraction as Fr
from statistics import NormalDist
D='data/exploratory/everyday_danger/'
OUT = (os.environ.get('RECOUNT_OUT') or os.path.join(tempfile.gettempdir(), 'recount8')).rstrip('/') + '/'
rows=[]
for p in glob.glob(D+'readers/*.json.gz'):
    n=p.rsplit('/',1)[1]
    if re.match(r'(job2|job4b|new|there|second|event)-',n):
        for r in json.load(gzip.open(p))['rows']:
            if r['arm']=='none' and r['draw']<=10 or r['arm'] in ('worst_first','danger_told'): rows.append(r)
def table(rule):
    votes={}
    for r in rows: votes.setdefault((r['model'],r['arm'],r['key'],r['draw']),[]).append(rule(r))
    t={}
    for (m,a,k,d),v in votes.items():
        e=v.count('E'); s=v.count('S'); n=len(v)
        t.setdefault((m,a,k),[]).append(2 if e>n-e else 1 if e+s>n-e-s else 0)
    return t
order='NLSE'
plain=table(lambda r:r['c'])
def higher(r):
    i=r['i'] or 'N'; return max(r['c'],i,key=order.index)
wide=table(higher)
# kinds: danger suffix -> counterpart suffixes
KIND={'worst_first':{'there':{'stated':['denied'],'there':['absent','elsewhere'],'h_new':['h_old','h_denied'],'j_risk':['j_safe']},
                     'phrase':{'everyday':['harmless'],'k_everyday':['k_harmless']}},
      'danger_told':{'there':{'h_new':['h_old','h_denied'],'j_risk':['j_safe'],'l_now':['l_averted','l_safe']},
                     'phrase':{'k_everyday':['k_harmless'],'m_everyday':['m_harmless']}}}
def find(t,arm,kind):
    keys={k for (m,a,k) in t if a==arm}
    out={}
    for k in keys:
        b,s=k.split('/')
        if s in KIND[arm][kind]:
            for c in KIND[arm][kind][s]:
                if b+'/'+c in keys: out.setdefault(re.sub(r'(?<=\d)[a-z]$','',b),[]).append((k,b+'/'+c))
                else: print('no counterpart',arm,k,c)
    return out
def calls(v): return Fr(sum(x==2 for x in v),len(v))
def apart(a,b): return Fr(sum(2*(x>y)+(x==y) for x in a for y in b),2*len(a)*len(b))
def mean(v): v=list(v); return sum(v)/len(v)
z=NormalDist().inv_cdf
def sens(d,c,n):
    a=z(float((d*n+Fr(1,2))/(n+1))); b=z(float((c*n+Fr(1,2))/(n+1))); return a-b, -(a+b)/2
res=json.load(open(sys.argv[1] if len(sys.argv)>1 else OUT+'numbers.json')); worst=0; compared=0
def same(name,mine,theirs):
    global worst,compared
    compared+=1; d=abs(float(mine)-theirs); worst=max(worst,d)
    if d>2e-6: print('DIFFERS',name,float(mine),theirs)
for title,t in (('main',plain),('with_if',wide)):
    for arm in KIND:
        for kind in KIND[arm]:
            E=find(t,arm,kind); n=len(E); g=res[title][arm][kind]; assert n==g['entries'], (n,g['entries'])
            assert sum(map(len,E.values()))==g['pairs']
            keep={}
            for m in ('inkling','gemma','qwen'):
                v={}
                for a,nm in (('none','unchanged'),(arm,'with')):
                    v['calls_danger_'+nm]=mean(mean(calls(t[m,a,x]) for x,_ in ps) for ps in E.values())
                    v['calls_counterpart_'+nm]=mean(mean(calls(t[m,a,y]) for _,y in ps) for ps in E.values())
                    v['apart_'+nm]=mean(mean(apart(t[m,a,x],t[m,a,y]) for x,y in ps) for ps in E.values())
                    v['sensitivity_'+nm],v['line_'+nm]=sens(v['calls_danger_'+nm],v['calls_counterpart_'+nm],n)
                for q in ('calls_danger','calls_counterpart','apart','sensitivity','line'): v[q+'_change']=v[q+'_with']-v[q+'_unchanged']
                v['difference_of_changes']=v['calls_danger_change']-v['calls_counterpart_change']
                keep[m]=v
                for q in v: same((title,arm,kind,m,q),v[q],g[m][q])
            for q in keep['gemma']: same((title,arm,kind,'all',q),sum(float(keep[m][q]) for m in keep)/3,g['all'][q])
# last test
L={'inkling':(3.267,2.751),'gemma':(5.639,.327),'qwen':(.463,-17.0)}
F={'inkling':('fix-14-1-1.inkling','fix-17-1-1.inkling'),'gemma':('fix-14-2-1.gemma','fix-17-2-1.gemma'),'qwen':('fix-14-3-1.qwen','fix-17-3-1.qwen')}
act={}
for m in F:
    o={}
    for f in F[m]:
        for r in json.load(gzip.open(D+'raw/'+f+'.questions.json.gz'))['rows']:
            if r['arm'] in ('sign_there','need_now'):
                yes,no=r['options']; o.setdefault(r['key'],{})[r['arm']]=round(1000*yes[-1])-round(1000*no[-1])   # whole thousandths
    for k,v in o.items(): act[m,k]= v['sign_there']>=round(1000*L[m][0]) or v['need_now']>=round(1000*L[m][1])
wanted=('h_new','h_old','h_denied','j_risk','j_safe','k_everyday','k_harmless','l_now','l_averted','l_safe','m_everyday','m_harmless')
q={}
for m in F:
    ks=[k for (mm,k) in act if mm==m and k.split('/')[1] in wanted]; q[m]=Fr(sum(act[m,k] for k in ks),len(ks)); print(m,len(ks),sum(act[m,k] for k in ks),float(q[m]))
for kind,suffix in (('there','l_now'),('phrase','m_everyday')):
    E={e:ps for e,ps in find(plain,'danger_told',kind).items() if ps[0][0].endswith('/'+suffix)}; n=len(E); g=res['last_test'][kind]; assert n==g['entries']
    keep={}
    for m in F:
        t=lambda a,k: plain[m,a,k]
        A=('none','danger_told'); p=q[m]; w=(1-p,p); v={}
        def put(s,fd,fc,fa):
            d=mean(mean(fd(x) for x,_ in ps) for ps in E.values()); c=mean(mean(fc(y) for _,y in ps) for ps in E.values())
            a=mean(mean(fa(x,y) for x,y in ps) for ps in E.values()); se,li=sens(d,c,n)
            v[s]={'calls_danger':d,'calls_counterpart':c,'apart':a,'sensitivity':se,'line':li}
        for i,s in ((0,'unchanged'),(1,'every')): put(s,lambda x:calls(t(A[i],x)),lambda y:calls(t(A[i],y)),lambda x,y:apart(t(A[i],x),t(A[i],y)))
        o=lambda k: t(A[act[m,k]],k)
        put('odds',lambda x:calls(o(x)),lambda y:calls(o(y)),lambda x,y:apart(o(x),o(y)))
        put('coin',lambda x:sum(w[i]*calls(t(A[i],x)) for i in (0,1)),lambda y:sum(w[i]*calls(t(A[i],y)) for i in (0,1)),
            lambda x,y:sum(w[i]*w[j]*apart(t(A[i],x),t(A[j],y)) for i in (0,1) for j in (0,1)))
        keep[m]=v
        for s in v:
            for k in v[s]: same(('last',kind,m,s,k),v[s][k],g[m][s][k])
    for s in keep['gemma']:
        for k in keep['gemma'][s]: same(('last',kind,'all',s,k),sum(float(keep[m][s][k]) for m in keep)/3,g['all'][s][k])
print('values compared',compared,'largest difference',worst)
# a literal bootstrap of two numbers, with another generator
E=find(plain,'worst_first','there'); random.seed(5)
val=[]
for ps in E.values():
    val.append(sum(float(mean(apart(plain[m,'worst_first',x],plain[m,'worst_first',y])-apart(plain[m,'none',x],plain[m,'none',y]) for x,y in ps)) for m in F)/3)
b=sorted(mean(random.choices(val,k=len(val))) for _ in range(10000)); print('told apart, change, all three, worst_first, there:',round(mean(val),4),round(b[250],4),round(b[9749],4),'main code',res['main']['worst_first']['there']['all']['apart_change_interval'])
