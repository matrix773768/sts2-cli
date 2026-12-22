"""Ancestor-cluster statistics. Unknown endpoint is never silently equated with loss."""
from brbase import *
COMPARISONS=[('M','X'),('M','L'),('Phi','X'),('X','L'),('Phi','L'),('M','Phi')]
def finite(x):
 return float(x)if x is not None and x!='?'and np.isfinite(x)else np.nan
def avg(values):
 v=np.array([finite(x)for x in values]);v=v[np.isfinite(v)]
 return float(v.mean())if len(v)else None
def ci(z,key='mean'):
 v=np.array([finite(x)for x in z]);v=v[np.isfinite(v)]
 n=len(v)
 if not n:return dict(n=0,mean=None,lo=None,hi=None)
 if np.ptp(v)==0:return dict(n=n,mean=float(v[0]),lo=float(v[0]),hi=float(v[0]))
 g=rng('world-bootstrap-10000',key,n)
 # Multinomial sufficient statistic for binary paired differences.
 if np.isin(v,[-1,0,1]).all():
  cnt=np.array([(v==1).sum(),(v==-1).sum(),(v==0).sum()])
  samples=g.multinomial(n,cnt/n,size=10000)
  d=(samples[:,0]-samples[:,1])/n
 else:
  d=np.concatenate([v[g.integers(n,size=(250,n))].mean(1)for _ in range(40)])
 l,h=np.quantile(d,[.025,.975])
 return dict(n=n,mean=float(v.mean()),lo=float(l),hi=float(h))
def paired(x,y,key):
 a,b=[np.array([finite(q)for q in z])for z in [x,y]];assert len(a)==len(b)
 ok=np.isfinite(a+b)
 delta=a-b
 lo=np.nan_to_num(a,nan=0)-np.nan_to_num(b,nan=1)
 hi=np.nan_to_num(a,nan=1)-np.nan_to_num(b,nan=0)
 counts=[int(((a==i)&(b==j)).sum())for i,j in [(1,0),(0,1),(1,1),(0,0)]]
 return dict(**ci(delta,key),effectOnComplete=avg(delta),armRate=avg(a[ok]),refRate=avg(b[ok]),rescued=counts[0],lost=counts[1],both=counts[2],neither=counts[3],unknown=int((~ok).sum()),lower=avg(lo),upper=avg(hi))
def calibration(rows,field='death'):
 bins=defaultdict(list)
 for x in rows:
  v=finite(x[field+'Pred']);a=finite(x[field])
  if not np.isfinite(a+v):continue
  bins[min(9,math.floor(v*10))].append((v,a))
 return [dict(bin=i,n=len(v),pred=float(np.mean([a for a,b in v])),observed=float(np.mean([b for a,b in v])))for i,v in sorted(bins.items())]
def corr(y,x):
 y=np.array(y);x=np.array(x);ok=np.isfinite(y+x)
 if sum(ok)<3 or np.std(y[ok])<1e-9 or np.std(x[ok])<1e-9:return None
 return float(np.corrcoef(y[ok],x[ok])[0,1])
def group_ci(data,key,fields):
 grouped=defaultdict(list)
 for r in data:grouped[r['world']].append(r)
 return [dict(field=f,**ci([avg(x.get(f)for x in g)for g in grouped.values()],[key,f]))for f in fields]
def app(d,z):
 for k,v in z.items():
  if isinstance(v,(float,int,bool,np.floating,np.integer)):d[k].append(v)
def roll(rows,keys):
 seen=defaultdict(list)
 for r in rows:seen[tuple(r[k]for k in keys)].append(r)
 return seen
