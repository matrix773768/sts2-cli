"""Restricted forecasting worker. No filenames, donor identities or simulator access.
stdin receives paid public rows, then only the requested probe values.
stdout emits requests and a vector of forecasts for each intervention.
"""
import sys, json
import numpy as np

def geometry(a):
    # Real mass belongs to the located interval. Only the proxy tails are
    # divided at midpoints, independently of the current search evidence.
    l=np.array([t[0]for t in a]);h=np.array([t[1]for t in a])
    assert np.all(l[1:]>=h[:-1]-1e-10)
    limits=np.r_[0.,(l[1:]+h[:-1])/2,1.]
    p=np.maximum(0,h-l)
    w=np.diff(limits)
    assert np.min(w-p)>-1e-10
    return w,p
def encode(a):
    w,p=geometry(a)
    b=np.array([r[2]for r in a],float)
    v=np.array([r[3]for r in a],float)
    live=np.array([r[4] is not None for r in a])
    x=np.array([r[4]['x']if r[4] else [0]*17 for r in a],float)
    key=[r[5][r[6]][1] if r[5] else None for r in a]
    axis=(np.cumsum(w)-.5*w)
    types=np.equal.outer(key,key)*1.
    # Public features only. This distance cannot justify merging states.
    scaled=x/np.array([28.,3,9,10,32,2,19,13,1.5,1.5,2,3,3,5,10,3,10])
    diff=(scaled[:,None,:]-scaled[None,:,:])**2
    price=np.abs(b[:,None]-b[None,:])
    similarity=np.exp(-.25*diff.sum(axis=-1)-price/15.)*.66+.34*types
    z=np.clip((b-b@w)/14.,-3.,3.)
    kd=.36+.38*similarity+.26*np.outer(z,z)
    kd[~live]=0.;kd[:,~live]=0.
    return w,p,b,v,live,axis,similarity,kd

def plan(t,k,method):
    w,p,b,v,live,axis,similarity,kd=t
    avail=np.flatnonzero(live)
    if k>=len(avail):return avail
    if method=='design':
        # Greedy posterior variance reduction for the arm average.
        cov=kd.copy()
        ids=[]
        for _ in range(k):
            z=(w@cov)**2/(.35+np.diag(cov))
            z[~live]=-1
            z[ids]=-1
            i=int(np.argmax(z))
            ids.append(i)
            cov-=np.outer(cov[i],cov[i])/(.35+cov[i,i])
        return np.array(ids,int)
    if method=='value':avail=avail[np.argsort(b[avail],kind='stable')]
    c=w[avail]/w[avail].sum()
    u=np.cumsum(c)-c/2
    ids=[]
    for x in (np.arange(k)+.5)/k:
        z=np.abs(x-u)
        z[ids]=np.inf
        ids.append(int(z.argmin()))
    return avail[ids]

def estimate(t,I,y):
    w,p,b,v,live,x,s,K=t
    n=len(w)
    result={}
    zero=np.zeros(n)
    def exact(name,a):
        r=np.array(a,copy=True)
        r[~live]=0
        r[I]=y
        result[name]=r.tolist()
    if len(I)==0:
        return {name:zero.tolist()for name in METHOD}
    # point = only physical mass, grid = each measured row's quadrature weight.
    here=zero.copy();here[I]=y
    ratio=p/np.maximum(w,1e-20)
    result['point']=(here*ratio).tolist()
    result['draw']=(ratio*here+(1.-ratio)*np.clip(here,-3.,3.)).tolist()
    exact('grid',zero)
    nearest=np.argmin(np.abs(x[:,None]-x[I][None,:]),axis=1)
    exact('limit',np.clip(y[nearest],-3.,3.))
    exact('spread',y[nearest])
    exact('mean',np.full(n,np.mean(y)))
    exact('nearest',y[np.argmax(s[:,I],axis=1)])
    kernel=K[:,I]@np.linalg.inv(K[I][:,I]+.35*np.eye(len(I)))
    exact('kernel',kernel@y)
    exact('shuffle',kernel@np.roll(y,1))
    exact('mask',zero)
    exact('damped',np.full(n,np.mean(y)*.60))
    exact('fit',np.mean(y)-.5*(b-b[I].mean()))
    return result
METHOD='point draw grid limit spread mean nearest kernel shuffle mask damped fit'.split()

def send(obj):
    sys.stdout.write(json.dumps(obj,separators=(',',':'),allow_nan=False)+'\n');sys.stdout.flush()
def receive():
    return json.loads(sys.stdin.buffer.readline())

if __name__=='__main__':
    while True:
        msg=receive()
        if msg is None:break
        arms=[encode(group)for group in msg['arms']]
        method=msg['select'];k=msg['k']
        plan_i=[plan(t,k,method)for t in arms]
        send([a.tolist()for a in plan_i])
        # Only the actual residuals at the chosen locations cross this boundary.
        ys=receive()
        send([estimate(t,I,np.array(y,float))for t,I,y in zip(arms,plan_i,ys,strict=True)])
