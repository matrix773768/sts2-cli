"""Portable paired resampling from frozen per-root averages. No parent reads."""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import csv,collections,itertools,sys
X=Path(__file__).resolve().parent
def run():
 results=[]
 for ith,t in enumerate(('Z','Z19','H','X')):
  with np.load(X/'units'/(t[0]+'.npz'),allow_pickle=False)as q:
   i=q['pairs']!='Inflame|Conflagration'if t=='Z19'else np.ones(len(q['ids']),bool)
   s=q['errors'][:,:,i].reshape(32,-1).T;keys=q['methods'].tolist();pairs=q['pairs'][i];fam=q['family'][i]
   names=[tuple(c.split('|'))for c in q['template'][i]];arms=q['arms'].tolist()
  assert s.shape[0]==len(pairs)and np.isfinite(s).all()
  rng=np.random.default_rng(573108+ith)
  order=list(dict.fromkeys(pairs));n=len(order)
  avg=np.stack([s[pairs==p].mean(0)for p in order])
  group=[fam[np.flatnonzero(pairs==p)[0]]for p in order];ng=collections.Counter(group)
  weight=np.array([1/(len(ng)*ng[f])for f in group])
  full=weight@avg;by=np.zeros((5000,32))
  # One draw of whole pairs jointly for all columns.
  for f in dict.fromkeys(group):
   ids=np.flatnonzero(np.array(group)==f)
   which=rng.integers(len(ids),size=(5000,len(ids)))
   by+=avg[ids[which]].mean(1)/len(ng)
  mapping={o:j for j,o in enumerate(sorted(set(names)))}
  root=np.array([mapping[o]for o in names])
  clusters=len(mapping);failed=0;valid=0;part=[]
  indices=[np.flatnonzero(pairs==p)for p in order]
  assert all(len(r)==256 for r in indices)
  # Collapse identical templates within each pair before resampling the common template identifiers.
  idx=np.array([order.index(p)for p in pairs])
  values=np.zeros((clusters,n,32));counts=np.zeros((clusters,n))
  np.add.at(values,(root,idx),s);np.add.at(counts,(root,idx),1.)
  while valid<5000:
   h=min(100,5000-valid);w=np.zeros((h,clusters))
   np.add.at(w,(np.arange(h)[:,None],rng.integers(clusters,size=(h,clusters))),1)
   d=w@counts;ok=(d>0).all(1);failed+=int((~ok).sum())
   est=(w[ok]@values.reshape(clusters,-1)).reshape(-1,n,32)
   part.append((weight[None,:,None]*est/d[ok,:,None]).sum(1));valid+=int(ok.sum())
  joint=np.vstack(part)
  def pos(m,k,a):return 16*a+keys.index('E'if m=='E'else m+str(k))
  def record(arm,k,what,coef):
   z=np.zeros(32)
   for j,v in coef:z[j]+=v
   u=np.percentile(by@z,[2.5,97.5]);v=np.percentile(joint@z,[2.5,97.5])
   results.append(dict(panel=t,arm=arm,k=k,contrast=what,point=full@z,pair_lo=u[0],pair_hi=u[1],template_lo=v[0],template_hi=v[1],roots=len(s),pairs=n,families=len(ng),templates=clusters,draws=5000,rejected=failed))
  for k in (4,16,64):
   for a,arm in enumerate(arms):
    for m,r in [*itertools.combinations('ABCDEV',2),('V','C')]:
     record(arm,k,m+'-'+r,[(pos(m,k,a),1),(pos(r,k,a),-1)])
    record(arm,k,'interaction',[(pos(m,k,a),v)for m,v in [('A',1),('B',-1),('V',-1),('C',1)]])
   for m in 'ABCDEV':
    if m=='E'and k!=4:continue
    record('G-A16',k if m!='E'else 0,m,[(pos(m,k,0),1),(pos(m,k,1),-1)])
  record('G-A16',-1,'A',[(pos('A',k,a),(-1)**a/3)for k in (4,16,64)for a in (0,1)])
  print(t,n,clusters,failed,'G-A16',results[-1]['point'])
  if t in ('Z','Z19'):assert abs(results[-1]['point']-(-.08897550962903561 if t=='Z'else -.04956995245919521))<1e-11
 return results
if __name__=='__main__':
 if '--build'in sys.argv:
  from common import job,tab
  with job('intervals'):tab('intervals',run())
 else:
  with (X/'tables/intervals.csv').open(encoding='utf-8-sig')as f:ref=list(csv.DictReader(f))
  for a,b in zip(ref,run(),strict=True):
   for k,v in b.items():
    if isinstance(v,str):assert a[k]==v
    else:assert abs(float(a[k])-v)<1e-10
  print('Verified',len(ref),'contrasts')
