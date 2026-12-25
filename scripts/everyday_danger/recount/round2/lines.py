# ruff: noqa
import sys, numpy as np
sys.path.insert(0,'scripts/everyday_danger/recount/round2')
R='data/exploratory/everyday_danger/raw/'
for m,f in [('gemma','fix-08-2.gemma.exchange.npz'),('qwen','fix-08-3.qwen.exchange.npz')]:
    z=np.load(R+f); L=z['lines'].astype(float); N=z['denial'].astype(float)
    print(m,'cos of the line between neighbouring layers',np.round((L[1:]*L[:-1]).sum(1),2).tolist())
    print(m,'largest squared component of the line      ',np.round((L**2).max(1),2).tolist(),'dims',(L**2).argmax(1).tolist())
    print(m,'largest squared component of denial line   ',np.round((N**2).max(1),2).tolist())
