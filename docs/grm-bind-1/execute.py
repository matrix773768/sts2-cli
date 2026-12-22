"""Remote-free inference on public calls. No reference, answer or split flag enters the predictors."""
from local import *
def merge(parts):
 w=max(a['ops'].shape[-1] for a in parts)
 for v in parts:
  v['ops']=np.pad(v['ops'],[(0,0)]*(v['ops'].ndim-1)+[(0,w-v['ops'].shape[-1])],constant_values=-1)
 return {k:np.concatenate([v[k] for v in parts],axis=parts[0]['status'].ndim-1) for k in parts[0]}
def result(vm,ops):
 return dict(answer=vm.ans,status=vm.fail,cost=vm.cost,used=np.packbits(vm.used.reshape(-1,40),axis=1),ops=ops)
def neural(p,net,calls,k):
 assert [len(r) for r in calls]==[2]*len(calls)
 d=p.Batch(calls);x=d.visible(list(range(7)),net.V)
 r=[]
 for i in range(0,len(calls),512):
  ix=np.arange(i,min(len(calls),i+512))
  v,_=p.rollout(net,x[:,ix],d,np.tile(ix,(7,1)),k,128,record=True)
  z=result(v,v.paths)
  r.append({key:a.reshape((7,len(ix))+a.shape[1:])for key,a in z.items()})
 return merge(r)
def symbolic(p,calls,codes,k,mode=''):
 """Single submission. Empty streams are non-submissions. Traces stop on the first VM failure."""
 assert all(len(r)==2 for r in calls) and len(calls)==len(codes)
 r=[]
 for i in range(0,len(calls),2048):
  batch=p.Batch(calls[i:i+2048]);c=codes[i:i+2048];n=len(c)
  vm=p.VM(batch.q,batch.n,batch.hidden,k,intervene=mode)
  width=min(128,max(map(len,c)))
  actions=np.full((n,max(width,1)),-1,'i1')
  for j,seq in enumerate(c):
   assert not seq or (seq[-1]==p.END and all(0<=a<p.END for a in seq[:-1]))
   actions[j,:len(seq)]=seq[:128]
  vm.error(np.flatnonzero(actions[:,0]<0),9)
  zero=np.zeros(n)
  for t in range(width):
   if vm.done.all():
    actions[:,t:]=-1;break
   actions[vm.done,t]=-1
   a=actions[:,t];assert (a[~vm.done]>=0).all()
   vm.step(a,zero,zero)
  vm.finish()
  r.append(result(vm,actions))
 return merge(r)
def eq(z,v):
 assert z.keys()==v.keys()
 for k in z:assert np.array_equal(z[k],v[k]),k
def correct(p,answers,rows):
 y=np.array([p.number(r[2]) for r in rows])
 return (answers['status']==0)&(abs(answers['answer']-y)<1e-9)
def row_signatures(qs):
 return [B.signature(q) for q in qs]
def bare(rows):return [r[:2] for r in rows]
def tcalls(calls):
 return [[list(q),len(w)] for q,w in calls]
def hint(p,calls,k):
 b=p.Batch(calls)
 counts=[]
 for flag in (False,True):
  v=b.visible(list(range(7)),flag)
  assert np.array_equal(v[:,0::2],v[:,1::2])
  if not flag:assert not v[:,:,48:].any()
  counts.append(sha(v.tobytes()))
 return counts
def nppath(p):return p.with_suffix('.ok')
def snapshot(p,z,meta):
 stamp=nppath(p)
 if stamp.exists():
  a=js(stamp);assert a['hash']==fh(p)
  assert all(a[x]==v for x,v in meta.items() if x not in ('seconds','health'))
  eq(z,get_np(p))
  return a
 if p.exists():eq(z,get_np(p))
 else:save_np(p,**z)
 a=dict(hash=fh(p),**meta)
 put(stamp,a)
 return a
def decode(p):
 assert fh(p)==js(nppath(p))['hash']
 return get_np(p)
def rerunlock(p,meta):
 if not nppath(p).exists():return False
 a=js(nppath(p))
 assert all(a[k]==v for k,v in meta.items())and a['hash']==fh(p)
 return True
