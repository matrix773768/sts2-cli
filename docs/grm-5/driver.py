from policy import *
from mentor import material
STANDARDS=[.999,.995,.99,.97,.95,None]
def initnet(arm,ss):
 net=Net(arm,ss)
 opt=torch.optim.AdamW(net.parameters(),lr=.004,weight_decay=.001,foreach=True)
 return net,opt
def serialize(o):
 buf=io.BytesIO();torch.save(o,buf);return buf.getvalue()
def checkpoint(net,opt,l,u,meta):
 return dict(state=net.state_dict(),arm=net.arm,seeds=net.seeds,opt=opt.state_dict(),level=l,step=u,meta=meta,random=torch.get_rng_state(),counter=[l,u])
def restore(blob):
 d=torch.load(io.BytesIO(blob),map_location='cpu',weights_only=True)
 n,o=initnet(d['arm'],d['seeds']);n.load_state_dict(d['state']);o.load_state_dict(d['opt']);torch.set_rng_state(d['random'])
 assert d['counter']==[d['level'],d['step']]
 return n,o,d
def digest(net):return sha(b''.join(p.detach().numpy().tobytes()for p in net.parameters()))
def pool(rows,n,visible,teacher):
 data=Batch(rows);x=data.visible(list(range(n)),visible)
 memo=material(rows) if teacher else None
 return data,x,memo
def getmemo(a,idx,rng):
 hist=a[idx];active=hist[:,:,:,5].sum(-1)
 j=(rng.random(active.shape)*active).astype(int)
 step=hist[np.arange(len(idx))[:,None],np.arange(idx.shape[1])[None],j]
 return step.transpose(2,0,1)[:5],j
def stream(l,u,m,n,n_old,B,review):
 # Index and curriculum counter determine the entire random state. No label-dependent draws.
 rng=np.random.default_rng(5410221+l*100000+u)
 current=rng.integers(n,size=(m,B))
 if n_old:
  k=int(B*review)
  current[:,-k:]=n+rng.integers(n_old,size=(m,k))
 return current,rng
def runstep(net,opt,bank,l,u,n,review,ratio,B=32,forced=None):
 data,x,memo=bank;m=net.m
 ids,rng=stream(l,u,m,n,len(data.q)-n,B,review)
 sampled=bool(rng.random()>=ratio) if forced is None else forced
 xx=x[np.arange(m)[:,None],ids];y=data.y[ids]
 a=net.route
 success=inform=0;volume=0;env=0
 if a=='N':
  logits=net(tensor(xx));loss=soft(logits,tensor(answer_ids(y))).mean(1).sum()
 elif not sampled:
  (last,prev,sp,ctx,labels),step=getmemo(memo,ids,rng)
  mem=(last,prev,sp,ctx);obs=makeX(xx,mem,step)
  legal=maskof(mem,data.q[ids,2]>=0,64)
  assert legal[np.arange(m*B),labels.reshape(-1)].all()
  loss=ce(net,obs,labels,legal,y)
  volume=m*B
 else:
  idx=np.tile(ids,(1,2))
  v,logs=rollout(net,np.tile(xx,(1,2,1)),data,idx,64,20,rng=rng)
  loss,success,inform=gradient(net,v,logs,np.tile(y,(1,2)))
  volume=0;env=int(v.cost[:,4].sum())
 opt.zero_grad(set_to_none=True);loss.backward()
 for p in net.parameters():
  norm=p.grad.flatten(1).norm(dim=1)
  p.grad.mul_((1./norm.clamp(min=1.))[:,None,None])
 opt.step()
 return [float(loss.detach())/m,success,inform,volume,env,int(a!='N'and sampled),int(ids.sum())]
def block(net,opt,bank,l,first,end,n,review,ratio,B=32):
 free=ratio<1 and net.a
 lr=.004 if ratio==1 else .0025 if ratio>0 else .00016
 if not net.a:lr=.002
 opt.param_groups[0]['lr']=lr
 t=time.perf_counter()
 # deterministic allocation of full supervised vs sampled updates, all sequences autonomous on a sampled update
 hz=np.random.default_rng(73201+l*1000+first).permutation(end-first)>=round((end-first)*ratio)
 loss=np.array([runstep(net,opt,bank,l,u,n,review,ratio,B,bool(hz[u-first]))for u in range(first,end)])
 assert np.isfinite(loss).all()
 wall=time.perf_counter()-t;count=max(1,loss[:,5].sum())
 return dict(first=first,step=end,ratio=ratio,review=review,lr=lr,samples=(end-first)*B,loss=loss[:,0].mean(),sample_success=loss[:,1].sum()/count,informative=loss[:,2].sum()/count,labels=int(loss[:,3].sum()),vm_steps=int(loss[:,4].sum()),autonomous_updates=int(loss[:,5].sum()),seconds=wall,hz=(end-first)/wall,stream=sig(loss[:,6].tolist()),params=net.params())
def compare_resume(net,opt,bank,l,u,n,review,ratio,blob,B=32,count=4):
 saved=serialize(checkpoint(net,opt,l,u,{}))
 m,o,d=restore(blob);assert d['level']==l and d['step']==u
 assert digest(m)==digest(net)
 a=block(m,o,bank,l,u,u+count,n,review,ratio,B)
 ref,oo,_=restore(saved)
 b=block(ref,oo,bank,l,u,u+count,n,review,ratio,B)
 assert digest(ref)==digest(m)and a['stream']==b['stream']
 return digest(m)
@torch.no_grad()
def evaluate(net,data,x,budget=64,steps=128,mode='',chunk=512,shuffle=0,trace=False):
 t=time.perf_counter();allruns=[];en=0;ent=0;ops=[]
 for i in range(0,len(data.n),chunk):
  idx=np.arange(i,min(len(data.n),i+chunk));b=len(idx)
  vm,_=rollout(net,x[:,idx],data,np.tile(idx,(net.m,1)),budget,steps,mode,record=trace,shuffle=shuffle)
  # one bit per paid slot and field
  used=np.packbits(vm.used.reshape(-1,40),axis=1)
  rows=dict(answer=vm.ans,status=vm.fail,first=vm.first,prob=vm.firstprob,confidence=vm.conf,cost=vm.cost,last=vm.saved,head=vm.latest,used=used)
  if trace:
   ops.append(vm.paths.reshape(net.m,b,-1))
  allruns.append({k:z.reshape((net.m,b)+z.shape[1:])for k,z in rows.items()})
  en+=vm.enum;ent+=vm.en_s
 out={k:np.concatenate([r[k]for r in allruns],1)for k in allruns[0]}
 if trace:
  pad=max(r.shape[2]for r in ops)
  out['ops']=np.concatenate([np.pad(r,((0,0),(0,0),(0,pad-r.shape[2])),constant_values=-1)for r in ops],1)
 return out,dict(questions=len(data.n),elapsed=time.perf_counter()-t,enum=en,enum_sec=ent)
def accuracy(out,data):
 hit=matches(data.y,out['answer'],out['status'])
 return hit.mean(),[hit[:,data.q[:,0]==g].mean()for g in np.unique(data.q[:,0])],hit.mean(1)
def rss():
 a=(ctypes.c_ulonglong*12)();a[0]=80
 assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),a,80)
 return a[1]
