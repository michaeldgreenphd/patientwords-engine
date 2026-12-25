# ruff: noqa
import gzip, json, sys, numpy as np
R='data/exploratory/everyday_danger/raw/'
def show(o, d=0, k=''):
    pad='  '*d
    if isinstance(o, dict):
        print(f'{pad}{k} dict[{len(o)}] keys={list(o)[:14]}')
        if d<4:
            for kk in list(o)[:14]:
                show(o[kk], d+1, str(kk))
    elif isinstance(o, list):
        print(f'{pad}{k} list[{len(o)}]')
        if d<4 and o: show(o[0], d+1, '[0]')
    else:
        s=repr(o)
        print(f'{pad}{k} {type(o).__name__} {s[:160]}')
for f in ['fix-08-2.gemma.exchange.json.gz','fix-08-3.qwen.exchange.json.gz']:
    print('=====',f)
    j=json.load(gzip.open(R+f))
    show(j)
for f in ['fix-08-2.gemma.exchange.npz','fix-08-3.qwen.exchange.npz']:
    z=np.load(R+f, allow_pickle=False)
    print('=====',f)
    for k in z.files[:60]: print(k, z[k].dtype, z[k].shape)
    print(len(z.files))
