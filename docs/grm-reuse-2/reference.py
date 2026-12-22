"""Post-submission numeric examiner. No use of the candidate evaluator or policy for labels."""
from common import *
# Independent evaluator inherited from the sealed parent and isolated from search.py.

def path(tag,c):return D/tag/(c+'.npz')
def ids(label):return js(X/'roster.json')['ids'][label]
# Independent enumeration. A names a pair, T a three-input expression, Q two disjoint pairs,
# C a T with a fresh column, L a T joined to an A.
A=[(i,j,k)for i in range(8)for j in range(i+1,8)for k in range(5)]
T=[(i,j,k)for i in range(140)for j in range(8)if j not in A[i][:2]for k in range(5)]
Q=[(i,j,k)for i in range(140)for j in range(i+1,140)if len(set(A[i][:2]+A[j][:2]))==4 for k in range(5)]
C=[(i,j,k)for i,(h,b,m) in enumerate(T)for j in range(8) if len(set(A[h][:2]+(b,j)))==4 for k in range(5)]
L=[(i,j)for i,(h,b,m) in enumerate(T)for j in range(140)if len(set(A[h][:2]+A[j][:2]+(b,)))==5]
assert (len(A),len(T),len(Q),len(C),len(L))==(140,4200,26250,105000,210000)
def shape(k,n):return L[n//5]+(n%5,)if k=='L'else {'A':A,'T':T,'Q':Q,'C':C}[k][n]
def calc(u,v,op):
 if op==0:return u+v
 if op==1:return u*v
 if op==2:return np.where(u<=v,u,v)
 if op==3:return np.where(u>v,u-v,0)
 assert op==4
 return np.where(v>u,v-u,0)
def evaluate(x,k,n):
 i,j,op=shape(k,n)
 a=x[i]if k=='A'else evaluate(x,'A' if k in ('T','Q')else 'T',i)
 b=evaluate(x,'A',j)if k in ('Q','L')else x[j]
 return calc(a,b,op)
def canonical(k,n):
 i,j,op=shape(k,n)
 a=('x',i)if k=='A'else canonical('A' if k in ('T','Q')else 'T',i)
 b=canonical('A',j)if k in ('Q','L')else ('x',j)
 if op==4:return (3,b,a)
 if op==3:return (3,a,b)
 h=[]
 for s in (a,b):h.extend(s[1:]if s[0]==op else [s])
 return tuple([op]+sorted(h,key=str))
@lru_cache(None)
def layers(k):
 return np.array({'T':T,'Q':Q,'A':A,'C':C}[k],dtype='i4')[::5,:2].T.copy()
def expand(x,y,k):
 i,j=layers(k);a=x[i];b=y[j]
 return np.stack([calc(a,b,m)for m in range(5)],1).reshape(-1,x.shape[1])
def candidates(x,y,chain):
 z=expand(x,x,'A')
 if chain:z=expand(z,x,'T')
 k='C' if chain else 'T';i,j=layers(k)
 first=z[i,0];b=x[j,0]
 possible=np.stack([calc(first,b,m)==y[0]for m in range(5)],axis=1).ravel()
 pool=np.flatnonzero(possible)
 for start,end in ((1,4),(4,24),(24,56)):
  hits=[]
  for m in range(5):
   loc=pool[pool%5==m];pairs=loc//5
   ok=np.all(calc(z[i[pairs],start:end],x[j[pairs],start:end],m)==y[start:end],axis=1)
   hits.append(loc[ok])
  pool=np.sort(np.concatenate(hits))
  if end==24:fit=len(pool)
 return fit,pool
def check_lesson(x,y,net,hidden,nested=False):
 prefix='big_' if nested else '';bank=C if nested else T;freq=Counter();pairs=defaultdict(set);counts=Counter()
 for l,(a,b,h)in enumerate(zip(x,y,hidden,strict=True)):
  assert np.array_equal(evaluate(a,'C'if nested else 'T',h),b)
  fit,pool=candidates(a,b,nested);assert h in pool
  begin,end=net[prefix+'offset'][l:l+2]
  assert net[prefix+'fit'][l]==fit and np.array_equal(net[prefix+'verified'][begin:end],pool)
  sub={bank[ix][0] for ix in pool}
  if len(sub)==1:
   goal=sub.pop();freq[goal]+=1
   if len(pool)==1:pairs[goal].add(bank[pool[0]][1:])
  else:goal=-1
  assert goal==net[prefix+'vote'][l]
  counts.update(dict(n=1,unique=int(goal>=0),ambiguous=int(goal<0),multiple=int(len(pool)>1),fit=fit,survive=len(pool),counterexamples=fit-len(pool)))
 return freq,pairs,counts

def matrix(x,ix):
 atoms=expand(x,x,'A');tri=expand(atoms,x,'T')
 a,b=all_pairs()[ix//5].T
 result=np.zeros((len(ix),x.shape[1]),'i4')
 for op in range(5):
  m=ix%5==op
  result[m]=calc(tri[a[m]],atoms[b[m]],op)
 return result
@lru_cache(None)
def all_pairs():return np.array(L,'i4')
def full(x,indices):
 # Only use for small sets on verification data.
 return np.stack([evaluate(x,'L',j)for j in indices])
def audit_row(x,y,idx,n,cap):
 live=n if n else cap
 assert 0<=n<=cap and np.all(idx[live:]==-1)
 assert len(set(idx[:live]))==live and np.all((idx[:live]>=0)&(idx[:live]<1050000))
 ok=np.array_equal
 p=matrix(x,idx[:live])
 assert np.flatnonzero((p==y).all(1)).tolist()==([live-1]if n else [])
 return int(idx[n-1])if n else -1
