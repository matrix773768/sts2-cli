"""Only partial subexpressions on question inputs, never a final combine."""
from student import *
def classify(lib):
 return np.isin(quad[:,0],lib).astype('i4')+np.isin(quad[:,1],lib)
OFFSETS=np.arange(103)*5
def description(f,score,lib,queue,sizes,y):
 # One descriptor per five queue positions. Only one-fragment scalars and ranks.
 ids=queue[:,OFFSETS].clip(0)
 a,b,_=quad[ids].transpose(2,0,1)
 h,l=np.where(score[a]>=score[b],a,b),np.where(score[a]>=score[b],b,a)
 p=score[h]+score[l];bits=np.isin(np.arange(140),lib)
 def extremes(mask):
  z=np.sort(np.where(mask,score,-1.))[::-1]
  return [z[0],z[1],z[2],z[0]-z[1],z[0]-z[2]]
 t=p[:,0].copy();t[sizes==0]=-1
 q=np.arange(3)[:,None]
 v=[q,np.log1p(OFFSETS)[None,:],np.log1p(sizes[:,None]),p,t[:,None]-p,p-t.max(),p-np.roll(p,1,axis=1),p-np.roll(p,-1,axis=1),
    score[h],score[l],bits[h],bits[l],*t,*extremes(bits),*extremes(~bits),np.mean(y==0),np.log1p(y.mean()),np.log1p(y.std()),np.log1p(y.max()),len(lib)]
 # 30 aggregate features, eight for each end.
 for k in (h,l):
  v.extend(f[k,i]for i in (0,2,3,5,6,9,12,14))
 assert len(v)==46
 return np.ascontiguousarray(np.stack(np.broadcast_arrays(*v),axis=2),'f8')
def static(x,y,net,fixed,libclass):
 start=time.perf_counter();z=atom_values(x);f=features(z,y);a=time.perf_counter()
 nn=prob(f,net);b=time.perf_counter()
 scores=nn[quad[:,0]]+nn[quad[:,1]]
 # Only the top 512 of each queue can ever be reached. Stable ties by full public permutation.
 ranking=fixed[np.argsort(-scores[fixed],kind='stable')]
 groups=libclass[ranking];queue=np.full((3,512),-1,'i4')
 size=np.zeros(3,'i4')
 for j in range(3):
  ids=ranking[groups==j][:512]
  size[j]=len(ids);queue[j,:len(ids)]=ids
 glob=groups[:512].astype('i4');c=time.perf_counter()
 meta=description(f,nn,net['lib'],queue,size,y);d=time.perf_counter()
 return (z,y,queue,size,glob,meta),[a-start,b-a,c-b,d-c]
def ties(p):
 return rng(int(p['nonce'][1]),'A').permutation(len(quad)).astype('i4')
def deep_order(s1,s2,lib,pack,bonus,tie,ops,full=False):
 # Exact ordering of the top 512: each legal pair has 5 distinct final ops.
 # Pair priority independent of the last operator. No pruning by its value.
 q=joins()
 left=s1+2.3*np.isin(trip[:,0],lib)+bonus*np.isin(np.arange(4200),pack)
 right=s2+1.25*np.isin(np.arange(140),lib)
 scores=left[q[:,0]]+right[q[:,1]]
 if full:
  order=tie[np.argsort(-scores[tie],kind='stable')][:103]
 else:
  data=scores[tie];threshold=np.partition(data,-103)[-103]
  heads=np.flatnonzero(data>threshold)
  cut=np.r_[heads[np.argsort(-data[heads],kind='stable')],np.flatnonzero(data==threshold)[:103-len(heads)]]
  order=tie[cut]
 return np.ascontiguousarray((order[:,None]*5+ops[order]).ravel()[:512],'i4')
def deep_ties(p):
 r=rng(int(p['nonce'][1]),'B')
 return r.permutation(210000).astype('i4'),r.random((210000,5)).argsort(1).astype('i4')
def deep_static(x,y,net):
 start=time.perf_counter();z=atom_values(x);t=three_values(z,x)
 f=features(t,y);g=features(z,y);a=time.perf_counter()
 # Ranking uses monotone log odds, bounded to keep recurrence prior finite.
 v=prob(f,net,True).clip(-9,9);u=prob(g,net,True).clip(-9,9)
 return (t,z,y,v,u),[a-start,time.perf_counter()-a]
def deep_rank(v,u,net,method,keys,full=False):
 pack=net['real']if method in ('true','mask')else net['random']if method=='random'else []
 bonus=0. if method=='mask'else 14.
 return deep_order(v,u,net['lib'],pack,bonus,*keys,full=full)
