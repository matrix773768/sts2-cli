from core import *
def reduced(p,net,rows):
 # Explicit paid attribute prefix, then one public reduction. This is a submission test only.
 out=[];g=rows[0][0][0]
 for j in range(0,len(rows),512):
  batch=rows[j:j+512];b=len(batch);d=p.Batch([r[:2]for r in batch]);x=d.visible(range(7),net.V)
  v=p.VM(*d.take(np.tile(np.arange(b),7)),64)
  validprefix(p,v,g)
  a=np.array([p.OP[RED[r-1]]for r in v.q[:,1]])
  v.step(a,np.zeros(v.N),np.zeros(v.N))
  y=np.array([t[2]for t in batch])
  assert np.array_equal(v.st[:,1,0],np.tile(y,7))and not v.done.any()
  ops=[np.full(v.N,p.OP[k],np.int8)for k in prefix(g)]+[a.astype(np.int8)]
  perm=np.random.default_rng(5119).permutation(p.K)
  for t in range(len(ops),128):
   if v.done.all():break
   h=v.last,v.prev,v.sp,v.context
   z=net(p.tensor(p.makeX(x,h,t))).numpy().reshape(v.N,-1)
   arg,conf=p.terminal(z[:,net.a:])
   choice=p.choose(net,z,p.maskof(h,v.q[:,2]>=0,64),None,False,perm)
   ops.append(np.where(v.done,-1,choice).astype(np.int8))
   v.step(choice,arg,conf)
   if t>=16:v.error(np.flatnonzero((v.last==p.OP['think'])&(v.prev==v.last)&~v.done),10)
  v.finish();a=v.ans.reshape(7,b);s=v.fail.reshape(7,b)
  out.append(dict(answer=a,status=s,hit=(s==0)&(a==y),paid=v.cost[:,0].reshape(7,b),ops=np.pad(np.stack(ops,1),((0,0),(0,128-len(ops))),constant_values=-1).reshape(7,b,128)))
 return {k:np.concatenate([z[k]for z in out],axis=1)for k in out[0]}
def applymode(p,net,rows,mode):
 if mode not in ('pre','rev','submit'):return evaluate(p,net,rows)
 merged={}
 for g in GS:
  sel=np.array([r[0][0]==g for r in rows])
  sub=[r for r,m in zip(rows,sel)if m]
  z=reduced(p,net,sub)if mode=='submit'else evaluate(p,net,sub,True,mode=='rev')
  for k,v in z.items():
   if k not in merged:merged[k]=np.empty((7,len(rows),*v.shape[2:]),v.dtype)
   merged[k][:,sel]=v
 return merged
def modes(i):
 return ['old','new','grid','pre','rev']+(['dev','submit']if i<2 else [])
def panel(k):return 'grid'if k in ('pre','rev','submit')else k
def runarm(arm):
 check();assert arm in ARMS
 p=controller();rows={k:frozen(k)for k in ('old','new','grid','dev')}
 assert rows['old']==unpack(parent('sealed/primary.gz'))
 for i,s in enumerate(STAGES):
  net=loadnet(p,arm,s)
  for k in modes(i):
   f=npfile(arm,i,k)
   if f.with_suffix('.check').exists():
    assert js(f.with_suffix('.check'))['plan']==fh('plan.json')
    arr(arm,i,k);continue
   safety();t=time.perf_counter()
   z=applymode(p,net,rows[panel(k)],k)
   if k=='old':oldcheck(arm,s,z,True)
   if k=='rev':
    sel=np.arange(len(rows['grid']))//6%5==2
    assert all(np.array_equal(w[:,sel],z[h][:,sel])for h,w in arr(arm,i,'pre').items())
   archive(arm,i,k,z,time.perf_counter()-t)
   print(now(),arm,s,k,round(time.perf_counter()-t,1),flush=True)
if __name__=='__main__':
 with job('infer-'+sys.argv[1]):runarm(sys.argv[1])
