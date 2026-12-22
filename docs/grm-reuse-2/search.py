"""Public solver. Shortlist formation uses separate subexpressions and their scores only."""
from syntax import *
LIBHASH='48e4f238516864a8e3d4bee3c655ded404f8b61b19f300572178fa4929db382c'
WIDE=80
@lru_cache(None)
def kernel():
 p=TMP/'engine.dll'
 assert fh(p)==LIBHASH
 return ctypes.CDLL(str(p))
def ptr(x):
 if isinstance(x,np.ndarray):
  assert x.dtype in ('i4','f4','f8')and x.flags.c_contiguous,(x.shape,x.dtype)
  return ctypes.c_void_p(x.ctypes.data)
 return int(x)
def call(fn,*xs):return getattr(kernel(),fn)(*map(ptr,xs))
def ties(p):
 r=rng(int(p['nonce'][1]),'B')
 return r.permutation(210000).astype('i4'),r.random((210000,5)).argsort(1).astype('i4')
def memory(net):
 a=net['plausible'];s=net['owner'];edit=net['operation'];conf=net['confidence']
 src=conf[s.clip(0)];add=np.array([0,2.4,2.4,1.45,0.])[edit]
 leaf=np.isin(np.arange(140),net['lib']);left=leaf[trip[:,0]]
 fixed=np.isin(np.arange(4200),net['real'])
 return dict(leaf=leaf,left=left,confirmed=fixed,copy=np.where(a>0,conf,-1.e9),rewrite=np.where(s>=0,.62*src+add,-1.e9))
def plan(n):return ('B','H')+tuple(m+str(i)for i in range(n)for m in 'RDE')
def static(net,mem,key,x,y,mask=15,domain=None):
 t=time.perf_counter_ns()
 f=atom_values(x);h=three_values(f,x)
 a=features(h,y);b=features(f,y);t1=time.perf_counter_ns()
 u=prob(a,net,True).clip(-9,9);v=prob(b,net,True).clip(-9,9);t2=time.perf_counter_ns()
 left=u+2.3*mem['left'];right=v+1.25*mem['leaf']
 l=np.stack([left,u+mem['copy'],u+mem['rewrite'],left+14.*mem['confirmed']])
 r=np.stack([right,v,v,right]);q=np.full((4,80),-1,'i4');s=np.full(q.shape,-1.e12);n=np.zeros(4,'i4')
 tie=key[0]if domain is None else domain
 t3=time.perf_counter_ns()
 assert call('propose',mask,len(tie),tie,joins(),l,r,q,s,n)==0
 t4=time.perf_counter_ns()
 return dict(h=h,f=f,y=y,ops=key[1],net=net,mem=mem,a=a,b=b,u=u,v=v,q=q,n=n,s=s,
   costs=[t1-t,t2-t1,t3-t2,t4-t3])
def describe(c,allowed):
 # Index sets are permitted public data. No reference to predicted full outputs.
 net=c['net'];mem=c['mem'];y=c['y']
 lane,pos=np.nonzero(c['q'][:allowed]>=0)
 ids=c['q'][lane,pos];a,b=joins()[ids].T
 t=trip[a];atom=t[:,0];u=c['u'][a];v=c['v'][b]
 desc=np.column_stack([lane,np.log1p(pos),c['s'][lane,pos],c['s'][lane,0]-c['s'][lane,pos],
   u,v,u+v,mem['leaf'][atom],mem['leaf'][b],atoms[b,2],t[:,2],atoms[atom,2],
   net['votes'][a],net['contexts'][a],net['plausible'][a],net['confidence'][a],mem['confirmed'][a],
   c['a'][a],c['b'][b]])
 n=len(a)
 fixed=np.array([len(net['real']),len(net['lib']),np.mean(y==0),np.log1p(y.mean()),np.log1p(y.std()),np.log1p(y.max()),len(np.unique(y))]).astype(float)
 ranks=c['s'][:allowed]
 gaps=np.column_stack((ranks[:,0],ranks[:,0]-ranks[:,1],ranks[:,0]-ranks[:,5]))
 shared=np.r_[fixed,gaps[:2].ravel()]
 ext=np.zeros((n,14))
 if allowed==3:
  src=net['owner'][a];valid=src>=0;o=src.clip(0)
  ext[valid,:11]=np.column_stack([net['operation'][a],net['multiplicity'][a],net['confidence'][o],
   net['votes'][o],net['contexts'][o],net['plausible'][o],c['u'][o],u-c['u'][o]])[valid]
  ext[:,11:]=gaps[2]
 data=np.column_stack((desc,np.broadcast_to(shared,(n,len(shared))),ext)).astype('f4')
 assert data.shape==(n,74)
 return data,(lane,pos,ids)
def bids(x,model):
 tree,n=model;p=np.empty(len(x))
 assert call('predict',tree,n,len(x),x,x.shape[1],p)==0
 return p
def priority(c,frame,tree):
 x,(lane,pos,_)=frame
 p=np.zeros((3,80));p[lane,pos]=bids(x,tree)
 idx=np.argsort(-p,axis=1,kind='stable')
 idx[0]=np.arange(80)
 row=np.arange(3)[:,None]
 return c['q'][row,idx],p[row,idx]
def trace(n,m,k):
 shape=(n,m)
 return dict(rank=np.zeros(shape,'i4'),ids=np.full((*shape,k),-1,'i4'),route=np.full((*shape,k),-1,'i4'),slot=np.full((*shape,k),-1,'i4'),dups=np.zeros((*shape,4),'i4'))
EMPTY=np.zeros((4,80))
def act(c,method,q,p,z,i,j,assemble=False):
 args=[z[k][i,j]for k in ('ids','route','slot','dups')]
 assert assemble or len(c['y'])==24
 r=call('act',method,len(args[0]),joins(),c['h'],c['f'],c['y'],c['ops'],q,p,c['n'],*args,assemble)
 z['rank'][i,j]=r
 return r
def build(trees,x,y,net,mem,key,method='E'):
 c=static(net,mem,key,x,y,7 if method=='E'else 3)
 q,p=priority(c,describe(c,3 if method=='E'else 2),trees)
 return c,q,p
def training(c):
 ids,back=np.unique(c['q'][:3][c['q'][:3]>=0],return_inverse=True)
 labels=np.zeros((len(ids),5),'i4')
 paid=call('training',joins(),c['h'],c['f'],c['y'],ids,len(ids),labels)
 assert paid==5*len(ids)
 return labels[back].astype('i1'),paid
def solver(m,ctx,model):
 if m in ['B','H']:return ctx['q'],EMPTY
 return priority(ctx,describe(ctx,2 if m=='D'else 3),model)
def deploy(x,y,net,key,mem,method,model,k=32):
 mask={'B':1,'H':8,'R':7,'D':3,'E':7}[method]
 ctx=static(net,mem,key,x,y,mask)
 t=time.perf_counter_ns();q,p=solver(method,ctx,model);s=time.perf_counter_ns()
 z=trace(1,1,k);r=act(ctx,ARMS.index(method),q,p,z,0,0)
 return z,ctx['costs']+[s-t,time.perf_counter_ns()-s]
