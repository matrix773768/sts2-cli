"""Discovery-only clustering and static order diagnostics."""
from db import *
from dfolds import perc,rerank
def matrix(mode):
 return np.concatenate([np.load(io.BytesIO(gzip.decompress(p.read_bytes())))for p in sorted((U/f'cache/{mode}').glob('*.gz'))],-1)
def corr(x,y):
 m=np.isfinite(x)&np.isfinite(y)
 if m.sum()<2 or min(np.std(x[m]),np.std(y[m]))<1e-10:return None
 return float(np.corrcoef(x[m],y[m])[0,1])
def stats():
 fold=[];summary=[];sets={};pol={};union={};order={}
 for mode in ['network','plain']:
  v=read(U/f'guard/{mode}.gz');rows=v['rows'];ord0=v['orders'];fold.extend([r for r in readtab('audit-'+mode) if r['method']!='F']+readtab('guard-'+mode))
  sets[mode]=set(r['id']for r in rows);pol[mode]=set(v['pool'])
  for r in rows:union.setdefault(r['id'],r)
  for m,n in [('O','I'),('O','F'),('I','F'),('naiveF','F')]:
   a={x:j for j,x in enumerate(ord0[m])};b={x:j for j,x in enumerate(ord0[n])}
   h=set(a)&set(b)
   summary.append(dict(arm=mode,left=m,right=n,n1=len(a),n2=len(b),both=len(h),common8=len(set(ord0[m][:8])&set(ord0[n][:8])),common96=len(set(ord0[m][:96])&set(ord0[n][:96])),medianAbsRank=np.median([abs(a[x]-b[x])for x in h]),maxAbsRank=max(abs(a[x]-b[x])for x in h),rankCorr=np.corrcoef([[a[x]for x in h],[b[x]for x in h]])[0,1]))
  for k,y in ord0.items():order[(''if mode=='network'else 'plain')+k]=y
 tab('fold_audit_final',fold);tab('rank_drift_final',summary)
 # Union supplemental pool. Newly screened panel aliases use network-first order.
 seen={}
 for r in union.values():
  if r['panel']in seen:r['drop']='observational alias'
  else:seen[r['panel']]=r['id']
 order['unionF']=rerank(list(union.values()),'F')
 put(U/'guard/static.gz',order)
 tag('guard_static',dict(test={k:len(v)for k,v in sets.items()},pool={k:len(v)for k,v in pol.items()},intersection=len(sets['plain']&sets['network']),union=len(union),pIntersection=len(pol['plain']&pol['network']),pUnion=len(pol['plain']|pol['network']),order=bind(U/'guard/static.gz')))
 print(lock('guard_static'))
def dedup():
 import torch
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.backends.cuda.matmul.allow_tf32=False
 v=read(U/'guard/network.gz');rows=v['rows'];ii={r['id']:j for j,r in enumerate(rows)}
 order=v['orders']['F'];idx=[ii[x]for x in order]
 a=matrix('network');assert a.shape==(2048,3,8384)
 n=len(idx);ds=a.reshape(512,4,3,-1)[:,:3,1].reshape(-1,len(rows))[:,idx].T.astype(float)
 y=torch.tensor(ds,dtype=torch.float64,device='cuda')
 m=y.isfinite().double();y=y.nan_to_num()
 # Shift and scale on marginal support before pairwise-complete moments.
 w=m.sum(1,keepdim=True);z=(y-m*(y.sum(1,keepdim=True)/w.clamp(min=1)));z=z/(z.norm(dim=1,keepdim=True).clamp(min=1e-15));sq=z*z
 rep=[];link=[];ranks=[];t=time.monotonic()
 for i in range(0,n,192):
  b=slice(i,i+192)
  c=m[b]@m.T;sm=z[b]@m.T;sn=m[b]@z.T;u=sq[b]@m.T-sm**2/c;v2=m[b]@sq.T-sn**2/c
  co=(z[b]@z.T-sm*sn/c)/torch.sqrt(u.clamp_min(0)*v2.clamp_min(0))
  ok=(c>=384)&(c>=.8*torch.minimum(w[b],w.T))&(u>1e-12)&(v2>1e-12)&(co.abs()>=.995-1e-9)
  co=torch.where(ok,co,0.).cpu().numpy()
  for j,data in enumerate(co,i):
   chosen=j
   if rep:
    hit=np.flatnonzero(data[rep])
    for z0 in hit:
     k=rep[z0];rho=corr(ds[j],ds[k])
     if rho is not None and abs(rho)>=.995:
      chosen=k;break
   if chosen==j:rep.append(j)
   else:
    x1,x2=a[...,idx[j]],a[...,idx[chosen]]
    link.append(dict(id=order[j],kept=order[chosen],rank=j+1,rep=chosen+1,delta=corr(ds[j],ds[chosen]),value=corr(x1[:,0],x2[:,0]),interaction=corr(x1[:,2],x2[:,2]),common=int((np.isfinite(ds[j])&np.isfinite(ds[chosen])).sum()),sameMask=np.array_equal(np.isfinite(x1),np.isfinite(x2))))
   ranks.append(chosen)
  if i%1152==0:update('dedup',min(i+192,n),n,t)
 tag('guard_clusters',dict(order=[order[j]for j in rep],n=n,peak=torch.cuda.max_memory_allocated(),links=put(U/'guard/links.gz',link),representatives=ranks))
 tab('guard_clusters',link[:96]);print(len(rep),n,len(link),time.monotonic()-t)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='corrected':stats()
  else:dedup()
