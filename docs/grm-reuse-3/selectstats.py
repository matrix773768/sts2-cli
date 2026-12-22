"""Portable paired analysis, independent of kit/score.py. One record per environment, case, paired seed and arm."""
import numpy as np
from pathlib import Path
import csv,random
ROOT=Path(__file__).resolve().parent
ARMS='EDFG'
GROUPS='IMVU'
SEEDS=(9461,15991,38327)
CONTRASTS=[('primary','MV','D',0),('keep','I','E',-3),('unfamiliar','U','E',-3),('modified','M','D',None),
 ('rebound','V','D',None),('curriculum','MV','F',None),('vs_parent','MV','E',None)]
def draw(n):
 r=random.Random(20261223)
 return np.stack([np.bincount([int(n*r.random())for _ in range(n)],minlength=n)for _ in range(10000)])
def outcome(a,k):
 first,checks,match,bad=np.moveaxis(a,-1,0)
 return np.where(bad,-1,((first>0)&(first<=k)&(checks==128)).astype('i1'))
def rates(data):
 return {k:outcome(data['data'],k)for k in (8,32,128)}
def split(data):
 layer=data['layer'];sub=data['sub']
 w={s:np.isin(layer,[GROUPS.index(c)for c in s])for s in ['IMVU','MV',*GROUPS]}
 w.update({name:sub==k for k,name in enumerate(['','M_top','M_base','V_one','V_multi'])if k})
 return w
def summary(x,y,m,boot):
 # Technical failures have code -1. For each endpoint assign every unresolved arm independently.
 low=(x==1).astype(int)-(y!=0);high=(x!=0).astype(int)-(y==1)
 denom=m.sum(1)*x.shape[-1];assert (denom>0).all()
 lo=(low*m[:,:,None]).sum((1,2))*100/denom;hi=(high*m[:,:,None]).sum((1,2))*100/denom
 ci=lambda z:np.percentile(boot@z/len(z),[2.5,97.5])
 a,b=ci(lo);c,d=ci(hi);x=x[m];y=y[m]
 lost=int(((x<0)|(y<0)).sum());n=int(sum(denom))
 return dict(n=n,left=(x==1).sum(),right=(y==1).sum(),gain=((x==1)&(y==0)).sum(),loss=((x==0)&(y==1)).sum(),unknown=lost,
  pp=lo.mean()if not lost else '',lower=lo.mean(),upper=hi.mean(),low=a,high=b,upper_low=c,upper_high=d,
  positive=(lo>0).sum(),negative=(hi<0).sum(),flat=((lo==0)&(hi==0)).sum(),omit_min=((lo.sum()-lo)/(len(lo)-1)).min(),omit_max=((hi.sum()-hi)/(len(hi)-1)).max())
def aggregate(d):
 n,q,s,arms,dims=d['data'].shape;assert arms==dims==4 and q%4==0
 assert list(d['env'])==sorted(d['env'])and np.array_equal(d['seed'],SEEDS[:s])
 groups=split(d);mat=draw(n)
 effects=[];acc=[];identity=[];worlds=[]
 for k,wins in rates(d).items():
  for layer,g in groups.items():
   for j,arm in enumerate(ARMS):
    a=d['data'][:,:,:,j][g];x=wins[:,:,:,j][g]
    observed=(a[...,0]>0)&(a[...,0]<=k)
    charged=np.where(observed,a[...,0],k);good=x==1;paid=charged[x>=0].sum()
    acc.append(dict(k=k,layer=layer,arm=arm,n=x.size,good=good.sum(),rate=good.mean(),plus=(x!=0).mean(),
       wrong=(observed&(x==0)).sum(),none=(~observed&(x==0)).sum(),unknown=(x<0).sum(),other=(good&(a[...,2]==0)).sum(),
       charged=paid,mean=paid/max(1,(x>=0).sum()),per100=100*good.sum()/max(1,paid)))
  for name,layer,base,threshold in CONTRASTS+[(f'{l}_{a}',l,a,None)for l in groups for a in 'EDF']:
   x=wins[:,:,:,3];y=wins[:,:,:,ARMS.index(base)];g=groups[layer]
   stats=summary(x,y,g,mat)
   key=dict(k=k,metric=name,layer=layer,base=base)
   test=k==32 and threshold is not None
   effects.append(dict(**key,**stats,threshold=threshold if test else '',passed=int(stats['low']>threshold+1.e-10)if test else ''))
   if (k==32 and '_'not in name.replace('vs_parent','vsparent'))or (k==32 and name=='IMVU_E'):
    for h in range(s):identity.append(dict(**key,seed=SEEDS[h],**summary(x[:,:,h:h+1],y[:,:,h:h+1],g,mat)))
    for i,c in enumerate(d['env']):
     a=x[i][g[i]];b=y[i][g[i]]
     worlds.append(dict(**key,env=c,n=a.size,G=(a==1).sum(),control=(b==1).sum(),gain=((a==1)&(b==0)).sum(),
      loss=((a==0)&(b==1)).sum(),unknown=((a<0)|(b<0)).sum(),pp=100*((a==1).mean()-(b==1).mean())))
 return dict(rates=acc,effects=effects,identity=identity,environment=worlds)
def verify():
 with np.load(ROOT/'main.npz',allow_pickle=False) as z:
  d=dict(z)
 assert np.unique(d['id']).size==d['id'].size
 total=0
 for k,values in aggregate(d).items():
  with open(ROOT/'tables'/(k+'.csv'),encoding='utf-8-sig')as f:rows=list(csv.DictReader(f))
  assert len(values)==len(rows)
  for r,a in zip(values,rows):
   for tag,v in r.items():
    if isinstance(v,(float,np.floating)):assert abs(float(a[tag])-v)<1.e-9
    else:assert a[tag]==str(v)
   if k=='effects'and r['k']==32 and r['metric']in [x[0]for x in CONTRASTS]:
    print(r['metric'],r['pp'],r['low'],r['high'])
  total+=len(values)
 print('confirmed',total)
if __name__=='__main__':verify()
