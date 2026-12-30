"""Minimal predictor. Input is only the queried intervals on each side."""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from predictss import receive,send,encode,plan
import numpy as np
def synth(z,ii,yy,other):
    w,p,b,v,live,x,s,k=z
    proxy=np.maximum(0.,w-p)
    measured=np.zeros(len(w),bool)
    measured[ii]=True
    tgt=live & ~measured
    known=np.zeros(len(w));known[ii]=yy
    if len(ii):
        dy=yy.mean()
        within=-.5*(b-b[ii].mean())
        cross=other.mean() if len(other) else 0.
        pooled=(other.sum()+yy.sum())/(len(ii)+len(other))
        h=k[:,ii]@np.linalg.inv(k[ii][:,ii]+.35*np.eye(len(ii)))
    else:
        dy=cross=pooled=0.
        within=np.zeros(len(w))
        h=np.zeros((len(w),0))
    def final(shift,cap=3.,limit=np.inf):
        # No rule interval is inferred from the proxy. Only nonnegativity
        # of the full remaining objective is used on unobserved prices.
        move=np.where(tgt,np.maximum(-b,np.clip(shift,-limit,limit)),0.)
        cash=(p@known+proxy@np.clip(known,-cap,cap)+w@move)
        return float(cash)
    base=(b+v)@w
    pred=dict(shallow=0.,point=final(0.,0.),draw=final(0.),grid=final(0.,np.inf),
        self9=final(0.,9.),mean=final(dy),fit=final(dy+within),both9=final(dy+within,9.,9.),
        cap9=final(dy+within,3.,9.),cap3=final(dy+within,3.,3.),
        shape=final(within),static8=final(within-8. if len(ii)else within),
        pooled=final(pooled+within),cross=final(cross+within),
        kernel=final(h@yy),rotated=final(h@np.roll(yy,1)))
    return [float(base),{k:float(val)for k,val in pred.items()}]
while True:
    msg=receive()
    if msg is None:break
    arrays=[encode(a)for a in msg['arms']]
    ids=[plan(x,msg['n'],msg['method'])for x in arrays]
    send([ii.tolist()for ii in ids])
    vals=[np.array(t,float)for t in receive()]
    send([synth(arrays[i],ids[i],vals[i],vals[i^1])for i in [0,1]])
