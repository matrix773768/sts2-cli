"""Portable statistics for main.npz. Only NumPy and stdlib. Environments are sorted lexically."""
from pathlib import Path
import csv,random,io
import numpy as np
BASE=Path(__file__).resolve().parent
WORLD='IMVU'
COLS='BHRDE'
IDENT=(9461,15991,38327,78691,99233,120011,145007)
TESTS=[('primary','MV','D',0),('keep','I','H',-3),('unfamiliar','U','B',-3),('modified','M','D',None),
 ('rebound','V','D',None),('schedule_MV','MV','R',None),('overall','IMVU','D',None),('schedule','IMVU','R',None)]
def sample(n):
 g=random.Random(20261222)
 # Independent NumPy frequency matrix; same random variates as Python choices.
 return np.stack([np.bincount([int(g.random()*n)for i in range(n)],minlength=n)for _ in range(10000)])
def select(data):
 a=data['arms'].tolist()
 idx=[[a.index(m if m in 'BH'else m+str(i))for m in COLS]for i in range(len(IDENT))]
 assert sorted(set(j for t in idx for j in t))==list(range(23))
 return data['data'][:,:,idx,:]
def hits(z,k):
 first=z[...,0]
 return (first>0)&(first<=k)&(z[...,1]==128)&(z[...,3]==0)
def masks(data):
 layer=data['layer'];sub=data['sub']
 groups={s:np.isin(layer,[WORLD.index(c)for c in s])for s in ('IMVU','MV',*WORLD)}
 groups.update({s:sub==i for i,s in enumerate(['','M_top','M_base','V_one','V_multi'])if i})
 return groups
def interval(d,draw):
 v=draw@d/len(d);lo,hi=np.quantile(v,[.025,.975])
 delete=(sum(d)-d)/(len(d)-1)
 return dict(pp=d.mean(),low=lo,high=hi,positive=int((d>0).sum()),negative=int((d<0).sum()),flat=int((d==0).sum()),drop_min=delete.min(),drop_max=delete.max())
def pair(x,y,g,mat):
 diff=x.astype(int)-y
 m=g[:,:,None]
 total=g.sum(1)*diff.shape[2]
 assert len(set(total))==1
 per=100*(diff*m).sum((1,2))/total
 return dict(n=int(total.sum()),first=int((x*m).sum()),second=int((y*m).sum()),gain=int(((diff==1)&m).sum()),loss=int(((diff==-1)&m).sum()),unresolved=0,**interval(per,mat))
def aggregate(data):
 z=select(data)
 assert z.shape==(96,256,7,5,4) and np.all(z[...,3]==0)
 masks0=masks(data);mat=sample(96);pairs=[];rates=[];samples=[];world=[];compat=[]
 for k in [8,32,128]:
  success=hits(z,k)
  for j,m in enumerate(COLS):
   arms=z[:,:,:,j];w=success[:,:,:,j]
   if j<2:arms=arms[:,:,:1];w=w[:,:,:1]
   for s,mask in masks0.items():
    won=w[mask];observed=arms[mask];r=observed[...,0]
    matched=(r>0)&(r<=k);cost=np.where(matched,r,k)
    rates.append(dict(k=k,arm=m,stratum=s,n=won.size,hit=won.sum(),rate=won.mean(),false_match=(matched&~won).sum(),
     exhausted=(~matched).sum(),other=(won&(observed[...,2]==0)).sum(),charged=cost.sum(),mean=cost.mean(),per100=won.sum()*100/cost.sum(),
     median_first=np.median(r[matched])if matched.any()else '',median_solved=np.median(r[won])if won.any()else ''))
   compat.append(dict(k=k,arm=m,like_old=.75*w[masks0['I']].mean()+.25*w[masks0['M_top']].mean()))
  for name,s,b,margin in TESTS+[(f'{s}_{b}',s,b,None) for s in masks0 for b in 'BHRD']:
   c=masks0[s];left=success[:,:,:,4];right=success[:,:,:,COLS.index(b)]
   values=pair(left,right,c,mat)
   key=dict(k=k,metric=name,layer=s,ref=b)
   pairs.append(dict(**key,**values,margin=margin,passed=''if margin is None else int(values['low']>margin+1e-10)))
   if k==32 and '_'not in name.replace('schedule_MV','schedule'):
    for j,id0 in enumerate(IDENT):
     samples.append(dict(**key,seed=id0,**pair(left[:,:,j:j+1],right[:,:,j:j+1],c,mat)))
    for i,env in enumerate(data['env']):
     w=left[i,c[i]];other=right[i,c[i]]
     world.append(dict(env=env,metric=name,n=w.size,first=w.sum(),second=other.sum(),gain=(w&~other).sum(),loss=(~w&other).sum(),pp=(w.mean()-other.mean())*100))
 return {'effects':pairs,'rates':rates,'identity':samples,'environment':world,'compatibility':compat}
if __name__=='__main__':
 with np.load(BASE/'main.npz',allow_pickle=False)as z:results=aggregate(dict(z))
 for key,rows in results.items():
  with (BASE/'tables'/(key+'.csv')).open(encoding='utf-8-sig')as stream:
   csvrows=list(csv.DictReader(stream))
  assert len(csvrows)==len(rows)
  for a,b in zip(rows,csvrows):
   for k,v in a.items():
    if isinstance(v,(float,np.floating)):assert abs(float(b[k])-v)<1e-9
    else:assert str(v if v is not None else '')==b[k]
 print('PASS',sum(map(len,results.values())))
 for row in results['effects']:
  if row['k']==32 and row['metric']in [d[0]for d in TESTS]:print(row['metric'],row['pp'],row['low'],row['high'])
