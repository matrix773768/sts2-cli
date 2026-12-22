"""Public grammar and permitted observation processing. All columns are distinct."""
from common import *
from itertools import combinations
atoms=np.array([(i,j,k) for i,j in combinations(range(8),2)for k in range(5)],'i4')
used=[set(map(int,r[:2]))for r in atoms]
trip=np.array([(i,j,k)for i,v in enumerate(used)for j in range(8)if j not in v for k in range(5)],'i4')
uc=[used[i]|{int(j)}for i,j,k in trip]
quad=np.array([(i,j,k)for i,j in combinations(range(140),2)if used[i].isdisjoint(used[j])for k in range(5)],'i4')
assert tuple(map(len,(atoms,trip,quad)))==(140,4200,26250)
@lru_cache(None)
def chain():
 return np.array([(i,j,k)for i,v in enumerate(uc)for j in range(8)if j not in v for k in range(5)],'i4')
@lru_cache(None)
def joins():
 return np.array([(i,j)for i,v in enumerate(uc)for j,w in enumerate(used) if v.isdisjoint(w)],'i4')
def candidate(tree,n):
 if tree==5:
  i,j=joins()[int(n)//5];return int(i),int(j),int(n)%5
 return tuple(map(int,(atoms if tree==2 else trip if tree==3 else quad if tree==4 else chain())[n]))
def run(x,y,k):
 if k==0:return x+y
 if k==1:return x*y
 if k==2:return np.minimum(x,y)
 if k==3:return np.maximum(x-y,0)
 if k==4:return np.maximum(y-x,0)
 raise ValueError(k)
def vector(X,tree,n):
 i,j,k=candidate(tree,n)
 if tree==2:return run(X[i],X[j],k)
 a=vector(X,3 if tree in (5,6) else 2,i)
 b=vector(X,2,j) if tree in (4,5)else X[j]
 return run(a,b,k)
def expression(tree,n):
 i,j,k=candidate(tree,n)
 a=i if tree==2 else expression(3 if tree in (5,6)else 2,i)
 b=expression(2,j) if tree in (4,5)else j
 if k==4:return (3,b,a)
 if k==3:return (3,a,b)
 items=[]
 for x in (a,b):
  if isinstance(x,tuple) and x[0]==k:items.extend(x[1:])
  else:items.append(x)
 return (k,*sorted(items,key=repr))
def blocks(x,y,tab):
 i,j,k=tab.T;a,b=x[i],y[j]
 out=a+b
 for op in range(1,5):out[op::5]=run(a[op::5],b[op::5],op)
 return np.ascontiguousarray(out,'i4')
def atom_values(x):return blocks(x,x,atoms)
def three_values(z,x):return blocks(z,x,trip)
def features(z,y):
 x=z.astype(float);y=y.astype(float)
 cx=x-x.mean(1,keepdims=True);cy=y-y.mean()
 r=np.sum(cx*cy,1)/np.maximum(1e-8,np.linalg.norm(cx,axis=1)*np.linalg.norm(cy))
 def m(v):return np.mean(v,1)
 return np.column_stack([r,abs(r),m(x==y),m(x>y),m(x<y),m(x==0),m((x==0)&(y==0)),
   m((x>0)&(y==0)),m((x==0)&(y>0)),m((y%np.maximum(1,x)==0)&(y>0)&(x>0)),
   np.log1p(m(x))/5,np.full(len(x),np.log1p(y.mean())/5),m(abs(x-y)/(x+y+1)),
   m((x-y)/(x+y+1)),m((x>0)&(y>0)&(x%np.maximum(1,y)==0))])
def prob(x,net,logit=False):
 from scipy.special import expit
 for j in range(3):
  x=x@net[f'w{j}']+net[f'b{j}']
  if j<2:np.maximum(x,0,out=x)
 return x.ravel() if logit else expit(x.ravel())
def sig(q):return sha(np.ascontiguousarray(q,dtype='<i4').tobytes())
def seed(s,label):
 return int(sha((str(s)+'/'+label).encode())[:16],16)
def rng(s,label):return np.random.default_rng(seed(s,label))

def triples():
 a,b,h=trip.T
 i,j,op=atoms[a].T
 return np.stack([i,j,b,op,h],1)
def typecode(k):return int(min(3,atoms[trip[k,0],2])*5+trip[k,2])
def oriented(k):
 i,u,h=map(int,trip[k]);a,b,op=map(int,atoms[i])
 return (b,a,u)if op==4 else (a,b,u)
def edits(t):
 a,b,c=oriented(t);z=int(trip[t,0])
 for offset in range(5):
  if t%5!=offset:yield t//5*5+offset,1
  if z%5!=offset:yield (z//5*5+offset)*30+t%30,2
 # Every legal binding, ordered roles for a directed inner operation.
 tag=typecode(t)
 for r in same_type()[tag]:
  d,e,f=oriented(r)
  if not ({d,e,f}-{a,b,c}):continue
  n=(f!=c)+min((a!=d)+(b!=e),(a!=e)+(b!=d)if tag<15 else 4)
  yield r,3 if n==1 else 4
@lru_cache(None)
def same_type():
 z=defaultdict(list)
 for i in range(4200):z[typecode(i)].append(i)
 return z
@lru_cache(None)
def possible(t):
 a=[[]for _ in range(5)]
 for i,c in edits(t):a[c].append(i)
 return a
def pp(f):return D/'public'/(f+'.npz')
def values(s,label,tree,ids,width):
 x=rng(s,label).integers(10,size=(len(ids),8,width),dtype='i4')
 y=np.stack([vector(a,tree,g)for a,g in zip(x,ids,strict=True)])
 return x,y
