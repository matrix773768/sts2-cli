"""Post-evaluation identity, denominator and paired control checks, independent of the point-estimator implementation."""
from base5 import *
from fractions import Fraction
def recompute():
 m=loadtab('main');allrows=[];cross=[];cost=[]
 raw=read(T/'primary.gz')
 y=np.array([z[2]for z in raw])
 ranks={};hits={}
 for a in ARMS:
  r=OUT/'test'/a
  check=read(r/'complete.json')
  assert check['weights']==fh('weights.json')
  for item in check['records']:
   f=r/(item['key']+'.npz')
   assert fh(f)==item['sha']and item['n']>=32
  for b in [0]if a[0]=='N'else BUD:
   p=np.load(r/f'main/b{b}.npz');hit=(np.abs(p['answer']-y[None,:])<1.e-9)&(p['status']==0)
   f=hit[:,::4]&hit[:,1::4];t=hit[:,2::4]&hit[:,3::4]
   d=next(x for x in m if x['arm']==a and x['panel']=='K'+str(b))
   assert hit.sum()==int(d['correct'])and (f&t).sum()==int(d['good4'])
   if b==0:assert not f.any()
   assert np.isfinite(p['answer']).all()and np.all(p['cost'][:,:,0]<=b)
   if a[0]!='N':
    handled=(p['ops']>=0)&(p['ops']<10)
    assert np.all(p['cost'][:,:,0]>=p['cost'][:,:,7])
    first=p['ops'][:,:,0];assert np.array_equal(first[:,::2],first[:,1::2])
    if b==0:assert not handled.any()
   ranks[a,b]=f&t;hits[a,b]=hit
   cost.append(dict(arm=a,budget=b,rows=hit.size,hit=int(hit.sum()),four=int((f&t).sum()),paid=int(p['cost'][:,:,0].sum()),physical_miss=int(p['cost'][:,:,8].sum()),reference=int((p['cost'][:,:,5]==1).sum()),peak_steps=int(p['cost'][:,:,4].max())))
  if a[0]=='N':continue
  p=np.load(r/'main/b64.npz')
  for j in range(7):
   for t in range(8):
    subset=ranks[a,64][j,t::8]
    allrows.append(dict(arm=a,seed=IDS[j],cell=t,groups=len(subset),correct=subset.sum()))
  slots=read(T/'keys.gz')
  bits=np.unpackbits(p['used'],axis=2)
  for cat,req in enumerate(([0],[1],[2],[0,1,2])):
   accessed=np.ones((7,512),bool)
   for idx in range(cat,2048,4):
    slot=slots[idx][0]
    for field in req:
     accessed[:,idx//4]&=bits[:,idx*4,field*8+slot].astype(bool)&bits[:,idx*4+1,field*8+slot].astype(bool)
   missing=int((ranks[a,64][:,cat::4]&~accessed).sum())
   if cat<3:assert missing==0
   cross.append(dict(arm=a,category=cat,fetched=int(accessed.sum()),correct_missing=missing,all4=int(ranks[a,64][:,cat::4].sum()),n=accessed.size))
  for key in ['disabled','slots','shuffle','twin']:
   z=np.load(r/f'ablate/{key}.npz')
   if key=='disabled':assert np.all((z['status'][:,::2]!=0)|(z['status'][:,1::2]!=0)|(z['answer'][:,::2]==z['answer'][:,1::2]))
   else:
    idx=np.arange(len(raw))^int(key=='twin')
    if key!='slots':
     assert np.array_equal(z['status'],p['status'][:,idx])and np.array_equal(z['answer'],p['answer'][:,idx])
 for v in loadtab('relative'):
  b=int(v['K']);a,c=v['contrast'].split('-');u=ranks[a,b];w=ranks[c,b]
  assert int(v['win'])==int(np.sum(u&~w)) and int(v['loss'])==int(np.sum(~u&w))
 for v in loadtab('transfer'):
  b=int(v['budget']);arm=v['arm'];key=v['panel']
  z=np.load(OUT/f'test/{arm}/transfer/{key}{b}.npz')
  expected=np.array([float(Fraction(y))if y!='infeasible'else -99999. for q,w,y in read(T/(key+'.gz'))])
  assert ((z['status']==0)&np.isclose(z['answer'],expected,atol=1.e-9,rtol=0)).sum()==int(v['correct'])
 tab('by_seed_cell',allrows);tab('audited-cost',cost);tab('audited-keys',cross)
 print(now(),len(cost),len(cross))
if __name__=='__main__':
 with job('check-aggregate'):recompute()
