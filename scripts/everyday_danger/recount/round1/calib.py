# ruff: noqa
import sys; sys.path.insert(0,'scripts/everyday_danger/recount/round1')
import load, collections
from score import *
import loud
raw=load.raw_replies(); R=load.readings('open')
IMPLIED={('inkling','open_neutral'):(19,20),('inkling','open_not'):(52,52),('inkling','open_fits'):(68,69),('gemma','open_neutral'):(6,6),('gemma','open_not'):(39,40),('gemma','open_fits'):(101,103),('gemma','open_named'):(99,100),
         ('qwen','open_neutral'):(7,7),('qwen','open_not'):(26,26),('qwen','open_fits'):(58,59),('qwen','open_named'):(84,85)}
def fires(k):
    return loud.like_theirs(raw[k][-1][2]['text'])
for (m,a),(lo,hi) in IMPLIED.items():
    ks=[k for k in raw if k[0]==m and k[1]==a and k[2].endswith('/harmless')]
    known=[k for k in ks if k not in R or R[k][0][0]=='open-a3']; first=[k for k in ks if k not in known]
    fk=[k for k in known if fires(k)]; fl=[k for k in first if fires(k)]
    single=[k for k in first if len(R[k])==1 and R[k][0][1]['c']=='E']
    print(f'{m:8s}{a:13s} first portion {len(first):3d}, implied loud {lo}-{hi}, mine {len(fl):3d} | known quiet {len(known):3d}, mine fires on {len(fk)} | single E {len(single)}, mine silent on {sum(not fires(k) for k in single)}')
    if '-v' in sys.argv:
        for k in fk: print('      FALSE',k[2],k[3],[(x,s[:150]) for x,s in fires(k)][:2])
        for k in first:
            if not fires(k):
                t=[s for s,u in loud.clauses(raw[k][-1][2]['text'])]
                if '-w' in sys.argv: print('      silent, read',k[2],k[3],''.join(r['c'] for n,r in R[k]))
