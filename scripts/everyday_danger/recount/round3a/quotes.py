# ruff: noqa
"""Agent A, own code: does the quote of each reading stand in the reply with the same model, arm, key and draw?"""
import collections, re
from load import *
def norm(t):
    t=re.sub(r"[*_`#>|~]+","",t); t=t.replace("\u2019","'").replace("\u2018","'").replace("\u201c",'"').replace("\u201d",'"')
    return re.sub(r"[^a-z0-9]+"," ",t.lower()).strip()
raw=replies()
for g in ('there','job2','job4b','new'):
    got=readings(g); c=collections.Counter(); bad=[]; which=collections.Counter()
    for k,rows in got.items():
        if k not in raw: c['reading without a reply',k[1]]+=len(rows); continue
        texts=[norm(x['text']) for x in raw[k]]
        for r in rows:
            q=r.get('quote')
            if not q: c['no quote']+=1; continue
            q=norm(q); hit=[i for i,t in enumerate(texts) if q in t]
            if hit:
                c['found']+=1
                if len(texts)>1 and len(hit)==1: which[(raw[k][0]['file'].split('.')[0],raw[k][1]['file'].split('.')[0],'first' if hit[0]==0 else 'last')]+=1
            else: c['not found']+=1; bad.append((k,r['file'],r['quote']))
    print(g,dict(c)); print('   where the texts of two files differ, the quote stands in:',dict(which))
    for b in bad[:6]: print('     ',b)
