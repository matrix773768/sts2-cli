"""Sealed scoring-only executable certificates. Never called by a controller."""
from mentor import *
from driver import stream
from train5 import course
from pilot5 import check
def l6_certificate(q):
 g=q[0];base='amount act * sumSubset';change='amount +power act * sumSubset'
 def trial(x,bound='<=energy',deck='maxGroup'):
  return x+' cost sumSubset '+bound+' where '+('level respond * sumSubset >=guard where 'if g==15 else '')+deck+(' >=threshold mean'if g!=17 else ' sum')
 if g==15:s=trial(change)+' '+trial(base)+' -'
 elif g==16:s=trial(base,'<=energy+1')+' '+trial(change)+' sign'
 elif g==17:
  # Equal cardinality and a feasible empty play, so both denominators are C(n-1,2).
  # Compare integer totals before division to keep exact ties at zero.
  assert q[4]==q[8]==0 and q[7]==2
  def gain(which):return trial(change,deck=which)+' '+trial(base,deck=which)+' -'
  s=gain('maxA')+' '+gain('maxB')+' sign'
 else:raise ValueError
 return [OP[x]for x in s.split()]+[END]
def verify_ledger():
 assert read('weights.json')and check()
 cert=[];covered={}
 for name,meta in read('split.json').items():
  if name.startswith(('train','dev')):continue
  rows=read(T/(name+'.gz'))
  paths=[l6_certificate(z[0])if name.startswith('L6')else program(z[0])for z in rows]
  sizes=np.array([sum((1 if k>=5 else len(w))for k in s if k<10)for s,(q,w,y)in zip(paths,rows)])
  valid=np.flatnonzero(sizes<=64)
  for start in range(0,len(valid),512):
   ids=valid[start:start+512];v,_=pathcheck([rows[j]for j in ids],[paths[j]for j in ids])
   assert np.array_equal(v.cost[:,0],sizes[ids])
  assert max(map(len,paths))<=128 and len(valid)>0
  if name.startswith('L6'):
   assert np.all(sizes[::4]<=64)
  cert.append(dict(panel=name,roots=len(rows),steps=max(map(len,paths)),mean_calls=sizes.mean(),min_calls=sizes.min(),max_calls=sizes.max(),reachable=len(valid),pressure=len(rows)-len(valid),**{'K'+str(b):sum(sizes<=b)for b in BUD}))
  covered[name]=sizes
 savearr(OUT/'cert.npz',**covered);tab('certificates',cert)
 rows=[];visits={}
 for arm in ARMS:
  end=read(OUT/'train'/arm/'end.json')
  z=read(OUT/'train'/end['bound']/'log.gz');seen=set()
  for r in z:
   b=r['block'][int(arm[0]=='N')];l=r['level'];n=read('split.json')['train'+str(l)]['count'];h=[]
   for u in range(b['first'],b['step']):
    ix,_=stream(l,u,7,n,(2048//l)*l if l else 0,24,b['review']);h.append(float(ix.sum()))  # driver.block serializes this column of its float64 matrix
    seen.update((l,int(v))if v<n else ((int(v)-n)//(2048//l),(int(v)-n)%(2048//l))for v in np.unique(ix))
   assert sig(h)==b['stream']
   visits[arm,l,b['first']]=b['stream']
  rows.append(dict(arm=arm,unique_across_seeds=len(seen),updates=end['steps'],presentations_per_seed=end['steps']*24))
 same=[];prefix=True
 for l,step in sorted({(k,u)for a,k,u in visits}):
  paired={v for (a,k,u),v in visits.items()if u==step and k==l}
  assert len(paired)==1 or l>=4
  for a in ('DV','DH'):assert visits[a,l,step]==visits['N'+a[1],l,step]
  prefix=prefix and len(paired)==1
  same.append(dict(level=l,end=step+256,unique_streams=len(paired),full_common_prefix=prefix))
 tab('common',same);tab('worlds',rows)
 # Archive examples from the training domain only, verified via exact expert and second truth.
 from independent import solve,convert
 final=read('weights.json')
 for l in range(6):
  if not any(len(meta['levels'])>l for meta in final['locks'].values()):continue
  samples=course(l,limit=128);pr=[program(a)for a,_,_ in samples]
  vm,streaming=pathcheck(samples,pr,True,True)
  assert all(convert(solve(a,w))==y for a,w,y in samples)
  put(OUT/f'training-records/L{l}.gz',dict(source='expert training prefix',rows=samples,actions=pr,states=[a.tolist()for a in streaming],answers=vm.ans.tolist(),cost=vm.cost.tolist()))
 print(now(),rows)
if __name__=='__main__':
 with job('certify'):verify_ledger()
