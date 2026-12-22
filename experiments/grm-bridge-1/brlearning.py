"""Fixed terminal ensemble readouts, identical data masks and within-menu comparators."""
from brbase import *
from brfeatures import *
from brpolicy import Player,probability,forward
from brstats import ci
def readout(k):
 d=np.load(U/f'tensors/{k}-network.npz',allow_pickle=False)
 w=Player('fit')
 y=d['y'];idx=np.isfinite(y).all(1);n=len(y);ids=d['seeds'][idx];x=d['x'][idx];y=y[idx]
 metrics=[];c=[];paired=[];scores=[]
 base={r['seed']:r['base']for r in read(U/f'design/{k}.gz')}
 y0=y[np.arange(len(y)),[base[s]for s in ids]]
 for arm in ARMS[1:]:
  q=mask(normalize(x,w.norm),arm).astype(float)
  ph=np.stack([probability(forward(q,z)[...,0])for z in w.owner[arm]])
  p=ph.mean(0);pick=p.argmax(1)
  yp=y[np.arange(len(y)),pick]
  u,l=np.triu_indices(4,k=1)
  true=y[:,u]-y[:,l];pred=p[:,u]-p[:,l]
  fact=(true!=0);acc=(pred*true>0)
  d0=yp-y0
  summary=dict(split=k,arm=arm,n=len(y),mixed=int((np.ptp(y,axis=1)>0).sum()),probability=p.mean(),observed=y.mean(),legacy=y0.mean(),brier=np.mean((y-p)**2),pairMAE=np.abs(true-pred).mean(),pairMSE=np.mean((true-pred)**2),nonTie=acc[fact].mean(),flipEligible=fact.sum(),takenSuccess=yp.mean(),delta=d0.mean(),skip=float(np.mean(pick==3)),probSpread=np.mean(np.ptp(p,axis=1)),seedSpread=ph.std(0).mean(),positive=float(np.mean(p.max(1))))
  metrics.append(summary)
  print(k,arm,round(summary['brier'],5),round(summary['takenSuccess'],4),round(summary['nonTie'],4))
  for b in range(10):
   ok=np.minimum((p*10).astype(int),9)==b
   if ok.any():c.append(dict(split=k,arm=arm,bin=b,n=ok.sum(),estimated=p[ok].mean(),observed=y[ok].mean()))
  scores.append(yp)
 for a,b in [(2,0),(1,0),(2,1)]:
  paired.append(dict(split=k,contrast=ARMS[1+a]+'-'+ARMS[1+b],**ci(scores[a]-scores[b],[k,a,b])))
 return metrics,c,paired
def run():
 a,b=readout('fit'),readout('development')
 for j,k in enumerate(['learning','reliability','dev-paired']):tab(k,a[j]+b[j])
 rows=readtab('curve-fit')
 cols=['loss','brier','pairMAE','netMAE','deathBrier','growthMAE']
 out=[]
 for role in ['train','development']:
  for arm in ARMS[1:]:
   for ep in range(1,21):
    sel=[r for r in rows if r['role']==role and r['arm']==arm and int(r['epoch'])==ep]
    assert len(sel)==5
    avg={}
    for col in cols:
     xs=[float(r[col])for r in sel if r[col]]
     if xs:avg[col]=np.mean(xs);avg[col+'Sd']=np.std(xs,ddof=1)
    out.append(dict(role=role,arm=arm,epoch=ep,**avg))
 tab('epochs',out)
if __name__=='__main__':
 with job():run()
