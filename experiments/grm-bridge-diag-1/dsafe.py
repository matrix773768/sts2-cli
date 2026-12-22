"""Discovery-only numerical guard. The original, unguarded run is preserved as F0."""
from db import *
import dfolds as df
from dfolds import columns,one,Judge,targets,pressure
def safe(w,tr):
 u=w[tr];ok=np.isfinite(u);cnt=ok.sum(0).clip(1)
 mu=np.nansum(u,0)/cnt;d=np.where(np.isfinite(w),w-mu,0.)
 sd=np.sqrt((d[tr]**2).sum(0)/cnt)
 return np.clip(d/np.where(sd>1e-4,sd,1.),-6,6)
def repair(mode):
 lock('protocol')
 rs=read(U/f'pool/{mode}.gz');x=df.data();vs=[r['view']for r in x];y=targets(x)
 j=Judge('discovery',vs,y,pressure)
 part=(old.rng('fold','discovery').permutation(512)%4).repeat(4)
 diagnostic=[]
 for purpose in ['unguarded','guarded']:
  if purpose=='guarded':df.trscale=safe
  for k,f in enumerate(df.base(vs,j.e,part)):
   tr=part!=k;g,t=df.prep(f,y.ravel(),tr)
   diagnostic.append(dict(version=purpose,fold=k,largest=abs(f[~tr]).max(),maxResidual=abs(t[~tr]).max(),mse=(t[~tr]**2).mean()))
   if purpose=='guarded':assert abs(f).max()<=6 and (t[~tr]**2).mean()<1
 if mode=='network':tab('scaling',diagnostic)
 sc=[q for q in df.scenarios(j,vs) if q[0]=='F']
 stages=[];audit={};t0=time.monotonic();offset=0
 for gen,(pp,_,_)in enumerate(df.blocks(mode)):
  n=len(pp);st=time.monotonic()
  a,b=[np.stack([columns(p,e)[0] for p in pp],-1).reshape(2048,-1)for e in [j.e,j.alt]]
  ref=U/f'cache/{mode}/{gen:03d}.gz'
  assert np.array_equal(a.reshape(2048,3,-1).astype('f'),np.load(io.BytesIO(gzip.decompress(ref.read_bytes()))),equal_nan=True)
  c=np.zeros((3,n*3));gain=np.zeros((2,n*3))
  for _,f,rel,tr,u,v,diff in sc:
   w=safe(a,tr)
   if rel:w=df.centre(w)
   z,out=one(w,*u[:2],tr,*u[2:]);mut=one(w,*v[:2],tr,*v[2:])[1]
   delta=abs(out-mut).max(0).reshape(3,n)
   r=audit.setdefault((f,rel),dict(arm=mode,method='F',fold=f,task=['abs','rel'][rel],baselineMax=float(diff),incMax=0.,changed=0,programs=0))
   r.update(incMax=max(r['incMax'],float(delta.max())),changed=r['changed']+int((delta.max(0)>1e-12).sum()),programs=r['programs']+n)
   assert not diff and not delta.max()
   gain[rel]+=np.sum(out*(2*u[-1][~tr,None]-out),0)/len(w)
   if not rel:
    alt=one(safe(b,tr),*u[:2],tr,*u[2:])[0]
    c+=np.stack([(z*alt).sum(0),(z*z).sum(0),(alt*alt).sum(0)])
  rep=(c[0]/np.sqrt(c[1]*c[2]+1e-13)).reshape(3,n)[:2].max(0)
  for i,p in enumerate(pp):
   r=rs['rows'][offset+i];assert r['id']==p['id']
   r.update(Fb=gain[0,i],Fr=gain[1,n+i],f_retest=rep[i])
  offset+=n;stages.append(dict(gen=gen,n=n,seconds=time.monotonic()-st,rss=health()['peak']))
  if gen%8==0:update('guard-'+mode,gen,64,t0)
 assert offset==8384
 rs['orders']['naiveF']=rs['orders']['F'];rs['orders']['F']=df.rerank(rs['rows'],'F')
 put(U/f'guard/{mode}.gz',rs);tab('guard-'+mode,audit.values());tab('guard-timing-'+mode,stages)
 print(mode,len(rs['orders']['F']),len(set(rs['orders']['F'][:96])&set(rs['orders']['O'][:96])),max(r['Fb']for r in rs['rows']),time.monotonic()-t0)
if __name__=='__main__':
 with job():repair(sys.argv[1])
