"""Receive the fixed coefficient list once, then only legal views and paid queries."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from predictss import encode,send,receive,plan
from basis import pred
import numpy as np
def run(t,I,y,F):
    w,p,b,v,live,axis,S,K=t
    out={}
    def put(name,r):
        d=np.array(r,copy=True)
        d[I]=y
        d[~live]=0.
        out[name]=d.tolist()
    put('grid',np.zeros(len(w)))
    put('static',F)
    if not len(I):
        for name in ('fit','pooled','hybrid','wrong','wrong_raw'):
            put(name,F)
    else:
        R=y-F[I]
        put('fit',np.mean(y)-.5*(b-b[I].mean()))
        put('pooled',F+.7*np.mean(R))
        weight=S[:,I]+.18
        alpha=len(I)/(len(I)+1.)
        mix=alpha*weight/weight.sum(axis=1)[:,None]
        put('hybrid',F+mix@R)
        put('wrong',F+mix@np.roll(R,1))
        put('wrong_raw',F+mix@(np.roll(y,1)-F[I]))
    return out
if __name__=='__main__':
    C=np.asarray(receive(),float);send(len(C))
    while True:
        job=receive()
        if job is None:break
        data=[encode(a)for a in job['views']]
        static=[np.array([pred(x,C)for x in a])for a in job['views']]
        asks=[plan(v,job['k'],'uniform')for v in data]
        send([r.tolist()for r in asks])
        answers=receive()
        send([run(v,I,np.array(y),z)for v,I,y,z in zip(data,asks,answers,static,strict=True)])
