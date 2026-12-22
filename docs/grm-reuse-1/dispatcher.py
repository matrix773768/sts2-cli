"""Auditable online dispatch. Candidate numbers and feedback are recorded AFTER each charged query."""
from rank import *
UNIT=np.ones(3,'i4')
EMPTY=np.zeros(1)
def call(fn,*xs):
 return getattr(dll(),fn)(*[ptr(v) if isinstance(v,np.ndarray)else int(v)for v in xs])
def expose(ctx):
 z,y,q,n,_,static=ctx
 f=np.zeros((309,56));ix=np.zeros((309,4),'i4');a=np.zeros((3,512,3))
 m=call('expose',quad,z,y,q,n,static,f,ix,a);assert 0<m<=309
 return f[:m],ix[:m],a
def mode(m):
 return {'N':0,'H':1,'R':2,'W':2,'S':3,'A':4,'M':3}[m[0]]
def strategy(name,weights,forests):
 if name in BASE:return mode(name),np.asarray(weights if name=='W' else UNIT,dtype='i4'),EMPTY,0
 k=('A'if name[0]=='M'else name[0])+name[1:]
 f,nt=forests[k]
 return mode(name),UNIT,f,nt
def buffer(limit):
 return np.full(limit,-1,'i4'),np.zeros((limit,3)),np.full(limit,-1,'i4'),np.full(limit,-1,'i4')
def act(ctx,policy,out,limit=512,shadow=False):
 z,y,queue,n,glob,static=ctx
 assert 1<=limit<=len(out[0])<=512
 k,w,forests,nt=policy
 assert k in range(5) and (k<=2 or nt>0)
 a=call('schedule',k,limit,quad,z,y,queue,n,glob,static,w,forests,nt,shadow,*out)
 return a
def deep_act(ctx,ids,limit):
 t,z,y,_,_=ctx
 a=np.zeros((limit,3))
 v=call('deep',limit,joins(),t,z,y,ids,a)
 return v,a
def normalize(y,p):
 return (float((p==y).mean()),float((np.abs(p-y)/(1+p+y)).mean()),float((p>y).mean()))
def tree_path(v,b,f,t):
 i=int(f[b])
 while True:
  a,l,left,right,w=f[t+5*i:t+5*i+5]
  if a<0:return w
  i=int(left if v[int(a)]<=l else right)
def score(v,forest,trees):
 return sum(tree_path(v,b,forest,trees)for b in range(trees))
def blind_choice(meta,counts,sizes,past,model,show):
 # Pure reference. Only the already-observed queue-specific prefix is legal.
 values=[]
 for j in range(3):
  n=counts[j]
  if n>=sizes[j]:continue
  assert n%5==0
  extra=[0]*10
  if show and n:
   hist=past[j];assert len(hist)==n
   best=max(hist,key=lambda row:(row[0],-row[1]))
   extra=[1,*np.mean(hist,0),*best,*np.mean(hist[-5:],0)]
  v=list(meta[j,n//5])+extra
  values.append((score(v,*model),j))
 return max(values)[1]
def online(ctx,policy,k):
 z,y,q,n,glob,meta=ctx;kind,w,f,t=policy
 hist=[[],[],[]];counts=[0]*3
 ids,trace,grp,alt=buffer(k)
 for i in range(k):
  if kind==0:j=int(glob[i])
  elif kind==1:j=max(h for h in range(3)if counts[h]<n[h])
  elif kind==2:j=min((h for h in range(3)if counts[h]<n[h]),key=lambda h:(counts[h]/w[h],-h))
  elif i==0 or counts[j]%5==0 or counts[j]==n[j]:j=blind_choice(meta,counts,n,hist,(f,t),kind==4)
  index=q[j,counts[j]];assert index>=0
  counts[j]+=1;ids[i]=index;grp[i]=j
  u,v,s=quad[index]
  pred=run(z[u],z[v],s)
  value=normalize(y,pred);trace[i]=value
  if value[0]==1:return i+1,(ids,trace,grp)
  hist[j].append(value)
 return 0,(ids,trace,grp)
def verify_trace(ctx,r,ids,res,action,limit):
 z,y,q,sizes,_,_=ctx
 assert 0<=r<=limit
 end=r or limit
 assert len(set(ids[:end]))==end and (ids[:end]>=0).all()and (ids[end:]==-1).all()
 assert (action[end:]==-1).all()and (action[:end]>=0).all()and (action[:end]<=2).all()
 for j in range(3):
  chosen=ids[action==j];assert len(chosen)<=sizes[j] and np.array_equal(chosen,q[j,:len(chosen)])
 assert not np.any(res[:end-1,0]==1)and (res[end-1,0]==1)==bool(r)
 return True
