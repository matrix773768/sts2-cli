"""Reporting with one resampled draw per natural start shared by all arms and room types."""
from recalc import read
from collections import defaultdict
import numpy as np
from pathlib import Path
import sys
ARMS=['P','Width','Top','Fresh','Carry']
CELLS=[str(k)+'.'+c for k in [1,2] for c in ['Weak','Normal','Elite','Boss']]
def cube(rows):
 bins=defaultdict(list);labels=[];data=[];sources={}
 for entry in rows:
  i=entry['ancestor'];source=entry['stratum']
  assert sources.setdefault(i,source)==source
  by={}
  for k,arms,x in entry['data']:
   a,=arms;assert a not in by and k==0
   by[a]=x
  if len(by)!=5:continue
  assert len({x[5]for x in by.values()})==1
  labels.append(str(entry['act'])+'.'+entry['room']);bins[i].append(len(data))
  data.append([[by[a][5]-by[a][0],by[a][1],by[a][2],by[a][8],by[a][9],by[a][11],by[a][12],by[a][13],by[a][14]] for a in ARMS])
 arr=np.asarray(data,float)
 return arr,np.asarray(labels),bins,sources
def summarize(p):
 panel=read(p/'paired.gz')['fight'];seed=read(p/'effective.json')['analysis']['seed']+8000
 arr,labs,bins,d=cube(panel);ids=list(bins)
 groups=[[i for i in ids if d[i]==k]for k in ['L','P']]
 weights=np.zeros(len(arr))
 for g in groups:
  for i in g:weights[bins[i]]=1/(2*len(g)*len(bins[i]))
 assert np.isclose(weights.sum(),1)
 means=[];pooled=arr.mean(axis=0);primary=np.average(arr,axis=0,weights=weights)
 for lab in ['primary','perFight']+CELLS+['Ponly','Lonly']:
  z=np.arange(len(arr))
  if lab in CELLS:z=z[labs==lab]
  if lab.endswith('only'):z=np.array([j for i,idxs in bins.items()if d[i]==lab[0]for j in idxs])
  included=set(z.tolist());count=sum(any(v in included for v in ii)for ii in bins.values())
  mean=primary if lab=='primary'else arr[z].mean(axis=0)
  for k,a in enumerate(ARMS):
   x=arr[z,k];u=mean[k]
   means.append(dict(sample=lab,arm=a,starts=count,battles=len(z),
                     loss=u[0],win=u[1],potions=u[2],policySec=u[3],elapsedSec=u[4],
                     triggers=u[5],changed=u[6],samples=u[7],bind=u[8],
                     wins=int(x[:,1].sum()),drunk=int(x[:,2].sum()),lossSum=int(x[:,0].sum()),
                     triggered=int((x[:,5]>0).sum()),changedFights=int((x[:,6]>0).sum()),bindings=int(x[:,8].sum()),
                     wall50=np.median(x[:,4]),wall95=np.percentile(x[:,4],95)))
 # Ratio of sums for pooled estimates, full cluster paired covariance for both weighting conventions.
 rng=np.random.default_rng(seed);N=10000
 ref=np.zeros((N,5,4));sumw=np.zeros_like(ref);count=np.zeros(N)
 for g in groups:
  sizes=np.array([len(bins[i])for i in g]);z=np.stack([arr[bins[i],:,:4].sum(axis=0)for i in g])
  for offset in range(0,N,40):
   picks=rng.integers(len(g),size=(40,len(g)));unit=slice(offset,offset+40)
   sumw[unit]+=z[picks].sum(axis=1);count[unit]+=sizes[picks].sum(axis=1)
   ref[unit]+=np.mean((z/sizes[:,None,None])[picks],axis=1)/2
 raw=sumw/count[:,None,None];pairs=[]
 for a,b in [('Carry','Width'),('Carry','P'),('Carry','Fresh'),('Fresh','Top'),('Width','P'),('Top','P'),('Fresh','P')]:
  j,k=ARMS.index(a),ARMS.index(b)
  for label,m,draw in [('primary',primary,ref),('perFight',pooled,raw)]:
   delta=m[k,0]-m[j,0]
   effect=draw[:,k,0]-draw[:,j,0]
   lo,hi=np.percentile(effect,[2.5,97.5])
   cleft,cright=np.percentile(draw[:,j,3]/draw[:,k,3],[2.5,97.5])
   pairs.append(dict(sample=label,arm=a,base=b,starts=len(ids),n=len(arr),hp=delta,lo95=lo,hi95=hi,win=m[j,1]-m[k,1],
        drinks=m[j,2]-m[k,2],ratio=m[j,3]/m[k,3],ratioLo95=cleft,ratioHi95=cright,seed=seed,
        gained=int((arr[:,j,1]>arr[:,k,1]).sum()),lost=int((arr[:,j,1]<arr[:,k,1]).sum()),
        better=int((arr[:,j,0]<arr[:,k,0]).sum()),worse=int((arr[:,j,0]>arr[:,k,0]).sum())))
 assert len(arr)<=len(panel)
 if len(arr)==len(panel):
  rows=read(p/'estimates.json')['effects']
  for r in pairs:
   if r['sample']=='primary':
    other=next(q for q in rows if q['group']=='fight'and q['arm']==r['arm']and q['base']==r['base'])
    for key in ['hp','win','drinks','ratio']:assert abs(other[key]-r[key])<1e-9
  for lab in CELLS:
   group=[r for r in rows if r['group']=='fight.cell.'+lab]
   by={r['arm']:r for r in means if r['sample']==lab}
   if (labs==lab).sum()==128:
    for row in group:
     assert row['n']==128
     for field,name in [('loss','loss'),('win','win'),('drinks','potions'),('cpu','policySec')]:
      assert abs(row[field+'A']-by[row['arm']][name])<1e-8 and abs(row[field+'B']-by[row['base']][name])<1e-8
 return dict(arms=means,comparisons=pairs,seed=seed,complete=len(arr),assigned=len(panel))
if __name__=='__main__':
 p=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs/combat-deep-1'
 z=summarize(p)
 assert z==read(p/'stratified.json')
 print('verified',len(z['arms']),len(z['comparisons']),z['complete'])
