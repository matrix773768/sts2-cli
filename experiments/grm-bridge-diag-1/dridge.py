"""Shared ridge heads. All standardization and tuning local to the training partition."""
from db import *
from dold import load,score
from brfeatures import normalize,scale
GRID=[16,64,256,1024,4096,16384,65536]
def transform(z,stats):
 return normalize(z,stats).astype(float)
def fit(x,y,lam):
 x=x.reshape(-1,x.shape[-1]);y=y.ravel();m=np.isfinite(y);x=x[m];y=y[m]
 mu=x.mean(0);x-=mu;avg=y.mean();y-=avg;u=np.any(x!=0,0)
 a=x[:,u];mat=a.T@a;mat.flat[::len(mat)+1]+=lam
 w=np.zeros(len(u));w[u]=np.linalg.solve(mat,a.T@y)
 return np.r_[w,avg-mu@w]
def pred(x,w):return x@w[:-1]+w[-1]
def condition(x,c):
 n,k,d=c.shape;a=x.shape[-1]
 # Broadcast public battle features. Fixed signed projection of option differences
 # avoids a saturated room-by-card interaction table.
 bc=np.broadcast_to(c[:,:,None],(n,k,4,d))
 val=np.broadcast_to(x[:,None],(n,k,4,a))
 r=interaction(x)
 return np.concatenate([val,bc,bc[...,:4]*val[...,2:3],(r[:,None,:,:,None]*bc[...,:4][:,:,:,None,:]).reshape(n,k,4,-1)],-1)
def interaction(x):
 delta=x-x[:,3:4];parts=[]
 # Stable projection on the common+raw prefix, separate 16-dimensional program sketch.
 for start,stop in [(0,714),(714,x.shape[-1])]:
  if stop<=start:continue
  z=delta[...,start:stop];d=z.shape[-1]
  w=rng('sketch',start).choice([-1.,1.],size=(d,16))/math.sqrt(max(16,d))
  parts.append(z@w)
 return np.concatenate(parts,-1)
def loss(n,y):
 m=np.isfinite(y).all(-1);d=n-y
 v=np.abs(d[...,:3]-d[...,3:4]).mean(-1)
 return np.where(m,v,0.).sum(1)/np.where(m.any(1),m.sum(1),np.nan)
def tune():
 r=lock('split');idx=r['train'];f=np.asarray(r['folds'])
 d=load();x=d['x'][idx,:,:714];c=d['c'][idx];a=d['a'][idx,...,0]
 rows=[];t=time.monotonic()
 for j in range(4):
  tr=f!=j;v=f==j;stats=scale(x[tr])
  z=transform(x,stats)
  xt=condition(z[tr],c[tr]);xv=condition(z[v],c[v])
  for lam in GRID:
   w=fit(xt,a[tr],lam);p=pred(xv,w);diff=loss(p,a[v])
   rows.append(dict(fold=j,lam=lam,mae=np.nanmean(diff),n=np.isfinite(diff).sum()))
  update('tune',j+1,4,t)
 choose=min(GRID,key=lambda k:np.average([r['mae']for r in rows if r['lam']==k],weights=[r['n']for r in rows if r['lam']==k]))
 tab('grid',rows);tag('lambda',dict(lam=choose,grid=GRID,split=fh(X/'split.json'),criterion='4-fold root-equal take minus skip paired net MAE, tie lower'))
 print(choose,health(),time.monotonic()-t)
if __name__=='__main__':
 with job():tune()
