"""Timing, negative tests, and small-domain audits before tier selection."""
from fit import *
from unittest import TestCase
class Invalid(TestCase):pass
def measure():
 import sklearn
 tic=time.monotonic()
 x,y,counts,summary=gather('pA');fields={};models={};memo={}
 for m in ('S','A'):
  z,dt=train(x,y,counts,m,0,24)
  fields[m]=[dt,len(x)];models[m+'0']=(z['forest24'],24)
  save(file('pilot',m),z)
 progress('pilot',1,5,tic)
 cases=names('pA')
 times=[];costs=[];checks=0;recorded=False;tamper=0
 for case in cases:
  net=load(file('models/strong',case));p=load(file('public',case))
  fixed=ties(p);group=classify(net['lib'])
  for i,(x0,y0)in enumerate(zip(p['x'],p['y'])):
   ctx,cost=static(x0,y0,net,fixed,group);costs.append(cost)
   z,y,queue,n,glob,stat=ctx
   if i<2:
    expected=[]
    for h in range(512):
     for j in (2,1,0):
      if h<n[j]:expected.append(queue[j,h])
   if i==0:
    # Future probes are not inputs. Alter all tail IDs and observations outside first four probes.
    changed=list(ctx);tail=queue.copy();tail[:,4:]=0;changed[2]=tail
    original=buffer(4);other=buffer(4)
    policy=strategy('A0',UNIT,models)
    assert act(ctx,policy,original,4)==act(changed,policy,other,4)
    assert all(np.array_equal(a,b)for a,b in zip(original,other))
    assert 'kind'not in p and 'gold'not in p and 'vx'not in p
    shuffled={k:v for k,v in reversed(list(p.items()))};shuffled.pop('id')
    assert np.array_equal(ties(shuffled),fixed)
    idx=rng(34,'row').permutation(24)
    test=static(x0[:,idx].copy(),y0[idx].copy(),net,fixed,group)[0]
    assert np.allclose(test[-1],ctx[-1],atol=1e-10)and np.array_equal(test[2],queue)
    tamper+=3
   for mode0 in (*BASE,'S0','A0','M0'):
    policy=strategy(mode0,[1,2,4],models)
    beg=time.perf_counter()
    dest=buffer(512);r=act(ctx,policy,dest)
    times.append(time.perf_counter()-beg);verify_trace(ctx,r,*dest[:3],512)
    if i<2:
     if mode0=='R':assert list(dest[0][:r or 512])==expected[:r or 512]
     a,u=online(ctx,policy,512);checks+=1
     assert a==r and all(np.allclose(l,h,rtol=0,atol=1.e-12)for l,h in zip(u,dest))
    if r>1 and r<512 and not recorded:
     for method in ('duplicate','append','over','swap'):
      ids,res,actions=[v.copy()for v in dest[:3]]
      if method=='duplicate':ids[1]=ids[0]
      if method=='append':ids[r]=ids[0]
      if method=='swap':ids[:2]=ids[:2][::-1]
      with Invalid().assertRaises(AssertionError):verify_trace(ctx,r,ids,res,actions,r-1 if method=='over'else 512)
      tamper+=1
     recorded=True
 progress('pilot',2,5,tic)
 assert recorded
 durations=[];support=[];audit=[]
 for c in names('pB'):
  p=load(file('public',c));net=load(file('models/strong',c));keys=deep_ties(p)
  support.append([len(net['real']),len(net['random'])])
  for j,(a,b)in enumerate(zip(p['x'],p['y'])):
   start=time.perf_counter();ctx,_=deep_static(a,b,net)
   for m in MULTI:
    ids=deep_rank(*ctx[3:],net,m,keys)
    t,res=deep_act(ctx,ids,512)
    if t:assert np.all(vector(a,5,ids[t-1])==b)
   durations.append(time.perf_counter()-start)
   if j==0:
    for m in MULTI:
     ids=deep_rank(*ctx[3:],net,m,keys,True)
     assert np.array_equal(ids,deep_rank(*ctx[3:],net,m,keys))
     # Separate Python evaluation of the online prefix.
     t,res=deep_act(ctx,ids,512)
     start=time.perf_counter()
     for h,cid in enumerate(ids[:t or 512]):
      pred=vector(a,5,cid);assert np.allclose(normalize(b,pred),res[h]) and (np.array_equal(pred,b)==(h+1==t))
     audit.append(time.perf_counter()-start)
 progress('pilot',3,5,tic)
 # All legal formulae on a five-column restriction, explicit trees against flattened ids.
 subset=[]
 for i,g in enumerate(uc):
  if max(g)>4:continue
  for j,k in enumerate(used):
   if max(k)>4 or k&g:continue
   u=int(np.flatnonzero(joins()[i*50:i*50+50,1]==j)[0])+i*50
   for s in range(5):subset.append(u*5+s)
 assert len(subset)==18750 and len(set(subset))==len(subset)
 toy=np.arange(8*24,dtype='i4').reshape(8,24)%10
 z=atom_values(toy);h=three_values(z,toy)
 for code in subset:
  i,j,s=candidate(5,code)
  assert np.array_equal(run(h[i],z[j],s),vector(toy,5,code))
 progress('pilot',4,5,tic)
 stores=sum(p.stat().st_size for p in D.rglob('*') if p.is_file())
 info=dict(at=now(),nA=len(costs),nB=len(durations),core=np.mean(times),setup=np.mean(costs,0).tolist(),b=np.mean(durations),audited=checks,deep_audit=sum(audit),toy=len(subset),fit=fields,coverage=summary,recovered=support,storage=stores,health=safety(),seconds=time.monotonic()-tic,negative=timed_count(tamper))
 put('pilot.json',info)
 progress('pilot',5,5,tic)
 print(info)
def timed_count(n):
 assert n==10
 return n
if __name__=='__main__':
 with job('measure'):measure()
