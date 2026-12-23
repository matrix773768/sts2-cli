"""Support-aware paired comparisons of terminal supervision, node sampling and XL."""
from refbase import *
from metrics_ref import boot,ci
def run():
 a=read(X/'A8192-roots.gz');b=read(X/'B-roots.gz')
 idx=[i for i,r in enumerate(a['rows'])if r['eligible']]
 assert b['order']==[a['rows'][i]['root']for i in idx]
 P={**{k:np.array(p)[idx]for k,p in a['models'].items()},**{k:np.array(p)for k,p in b['models'].items()}}
 g=boot(len(idx));out=[]
 for endpoint in [1,2]:
  y=np.array([a['rows'][i]['y'+str(endpoint)]for i in idx],float);i,j=np.triu_indices(4,1)
  d=y[:,i]-y[:,j];u=np.arange(len(y))
  def metric(k):
   p=P[k];s=p[:,i]-p[:,j];t=p.argmax(1)
   score=(s*d>0)+.5*((s==0)&(d!=0))
   return dict(win=y[u,t],rank=score.sum(1)/(d!=0).sum(1).clip(1),skip=(t==3)*1.)
  for pos in ('s0','s1','s2','mean'):
   for ver in ('last','matched','dev_min'):
    tests=[(f'{k}.32768.{pos}.{ver}',f'R1.32768.{pos}.{ver}')for k in ('R2','R3')]
    if ver=='matched'and pos=='mean':tests+=[(f'R1.8192.mean.{ver}','XS-Ref-parent.8192.mean.last.h1')]
    for high,low in tests:
     v,w=metric(high),metric(low)
     r=dict(target=endpoint,arm=high,base=low)
     for field in ('win','rank','skip'):
      delta=v[field]-w[field];sel=(d!=0).any(1)if field=='rank'else np.ones(len(y),bool)
      lt,rt=ci((g@delta)/(g@sel.astype(float)))
      r.update({field:delta[sel].mean(),field+'_lo':lt,field+'_hi':rt})
      if field=='win':
       r.update(net=int(delta.sum()),saved=int((delta>0).sum()),lost=int((delta<0).sum()))
     out.append(r)
 table(X/'tables/paired.csv',out)
if __name__=='__main__':run()
