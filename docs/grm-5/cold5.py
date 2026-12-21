from blind import *
from rates import pred
from world import effects
def verify_gate(ds,v,rows,net):
 assert np.array_equal(v[:,::2],v[:,1::2])
 assert np.array_equal(ds.n[::2],ds.n[1::2])
 for i,(q,w,_)in enumerate(rows):
  for j,r in enumerate(w):
   assert list(ds.hidden[i,:,j])==list(effects(r))
 # Check public availability before executing the first instruction. The full candidate space uses the same public focus rule.
 ix=np.arange(len(rows));vm=VM(ds.q,ds.n,ds.hidden,64)
 for budget in (0,64):
  legal=maskof([vm.last,vm.prev,vm.sp,vm.context],ds.q[:,2]>=0,budget)
  assert np.array_equal(legal[::2],legal[1::2])
  for row in np.unique(legal,axis=0):
   allowed={i for i,t in enumerate(row)if t}
   flat={int(PREFIX[j]+i)for j,l in enumerate(DOMAIN)for i,a in enumerate(l)if OP[a]in allowed}
   assert flat==allowed
def compare(net,arm,k,panel,b,steps,partial=False):
 original=pred(arm,k);length=len(panel[0].q)
 replay,_=evaluate(net,*panel,b,steps,trace=True)
 stats=Counter();drift=0.
 for f,v in replay.items():
  u=original[f][:,:length]
  if f=='ops'and partial:
   assert (u[:,:,v.shape[2]:]==-1).all()
   u=u[:,:,:v.shape[2]]
  if f in ('prob','confidence'):
   drift=max(drift,float(abs(u-v).max()))
   assert drift<1.e-5
  else:assert np.array_equal(u,v),(arm,k,f)
 assert np.all(replay['cost'][:,:,0]<=b)
 if net.a:
  z=replay['ops'];active=z>=0
  slots=panel[0].n[None,:,None]
  calls=np.where(active&(z<5),slots,np.where(active&(z<10),1,0))
  # Over-limit attempt is not charged.
  accepted=calls*(calls.cumsum(-1)<=b)
  assert np.array_equal(accepted.sum(-1),replay['cost'][:,:,0])
  assert np.array_equal(active.sum(-1),replay['cost'][:,:,4])
  assert (replay['cost'][:,:,0]>=replay['cost'][:,:,7]).all()
  if k.startswith('main'):
   first=z[:,:,0];assert (first[:,::2]==first[:,1::2]).all()
   assert np.array_equal(replay['first'][:,0::2],replay['first'][:,1::2])
 return dict(arm=arm,key=k,n=length,seeds=7,drift=drift,exact_discrete=length*7)
def run(arm):
 m=locked(arm)
 receipts=read(OUT/f'test/{arm}/complete.json')
 for r in receipts['records']:assert r['sha']==fh(OUT/'test'/arm/(r['key']+'.npz'))
 rows=test('primary');panel=present(rows,V=m.V);verify_gate(*panel,rows,m)
 checks=[]
 for b in ([0]if not m.a else BUD):
  checks.append(compare(m,arm,'main/b'+str(b),panel,b,128));print(now(),arm,b,flush=True)
 if m.a:
  for t in (3,8):checks.append(compare(m,arm,'main/s'+str(t),panel,64,t))
 for key in TRANSFER:
  z=present(test(key)[:32],V=m.V)
  for b in ([0]if not m.a else BUD):
   checks.append(compare(m,arm,'transfer/'+key+str(b),z,b,128,True))
 tab('cold-'+arm,checks)
if __name__=='__main__':
 with job('cold-'+sys.argv[1]):run(sys.argv[1])
