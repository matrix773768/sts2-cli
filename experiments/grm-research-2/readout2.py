"""Paired readout. One score per start, unknowns explicitly bounded."""
from arena2 import *
def paired(name,require=True):
 cfg=lock(name);z=list(result(name));assert len(z)%2==0
 a=assignment(cfg);xs=[]
 if require:assert len(z)==2*len(a)
 for (s,ref),(l,x),(r,y)in zip(a,z[::2],z[1::2]):
  assert s==x['seed']==y['seed']and x['arm']=='L'and y['arm']==cfg['arm']
  d=dict(seed=s,statusL=x['status'],statusC=y['status'],changed=len(y['changed']),first=(y['changed']or [None])[0],offersL=len(x['cards']),offersC=len(y['cards']),hashL=l[3],hashC=r[3])
  for k in ('reach1','clear1','reach2','clear2'):
   l0,r0=x['metrics'][k],y['metrics'][k]
   d[k+'L']=l0;d[k+'C']=r0
  for k,v in (('L',x),('C',y)):
   b=next((t for t in v['entries']if t['act']==2),{})
   d['boss'+k]=b.get('enemy');d['deck'+k]=b.get('cards');d['hp'+k]=b.get('hp')
   d['battles'+k]=v['battles']
   for key in ('cards','changed'):d[key+'_'+k]=len(v[key])
   d['skips'+k]=sum(m[1]==3 for m in v['cards'])
  xs.append(d)
 return xs
def ci(x,y,tag='main',rep=30000):
 known=[(a,b)for a,b in zip(x,y,strict=True)if '?'not in [a,b]]
 n=len(known)
 if not n:return dict(n=0)
 s=sum(b>a for a,b in known);f=sum(a>b for a,b in known);dif=s-f
 u=Counter((a,b)for a,b in zip(x,y)if '?'in [a,b]);lo=hi=dif
 for (a,b),cnt in u.items():
  lo+=cnt*((0 if b=='?'else b)-(1 if a=='?'else a))
  hi+=cnt*((1 if b=='?'else b)-(0 if a=='?'else a))
 z=rng('read',tag).multinomial(n,np.array([s,f,n-s-f])/n,rep);bs=(z[:,0]-z[:,1])/n
 l,h=np.quantile(bs,[.025,.975])
 return dict(n=n,assigned=len(x),knownL=sum(a for a,b in known),knownC=sum(b for a,b in known),saved=s,lost=f,net=dif,delta=dif/n,l=l,h=h,lower=lo/len(x),upper=hi/len(x))
def stat(v,k='clear2',name='peek'):
 return ci([x[k+'L']for x in v],[x[k+'C']for x in v],name+k)
def report(name,peek=False):
 xs=paired(name,not peek)
 if not xs:return
 z={k:stat(xs,k,name)for k in ['reach1','clear1','reach2','clear2']}
 print(name,len(xs),round(float(np.mean([x['changed']for x in xs])),3),sum(bool(x['changed'])for x in xs),z['clear2'])
 if not peek:
  tab('worlds-'+name,xs)
  put(X/(name+'-summary.json'),z)
if __name__=='__main__':
 for k in sys.argv[1:]:report(k.removeprefix('~'),k.startswith('~'))
