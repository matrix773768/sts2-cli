"""Same batch stream, initialization and parameter count. No mutable test selection."""
from brbase import *
from brfeatures import *
import torch
from torch import nn
import torch.nn.functional as F
class Shared(nn.Module):
 def __init__(self,m):
  super().__init__()
  self.enc=nn.Sequential(nn.Linear(m,128),nn.Tanh(),nn.Linear(128,64),nn.Tanh())
  self.direct=nn.Linear(64,3)
  self.aux=nn.Sequential(nn.Linear(64+DIM,48),nn.Tanh(),nn.Linear(48,2))
 def forward(self,x,c):
  h=self.enc(x)
  a=self.direct(h)
  cond=torch.cat([h[:,None].expand(-1,c.shape[1],-1,-1),c[:,:,None].expand(-1,-1,4,-1)],-1)
  return a,self.aux(cond)
def mean(l,z):
 u=torch.isfinite(z)
 return torch.where(u,l,0.).sum()/u.sum().clamp(min=1)
def delta(h):return h-h[...,3:4]
def pair(y):
 a,b=torch.triu_indices(4,4,1,device='cpu')
 return y[...,a]-y[...,b]
def loss(net,b,stats,aidx,bidx):
 x,y,c,aux,g=b
 h,a=net(x,c);q=h[...,0];p=q.sigmoid()
 def mse(x,y):return mean((x-y.nan_to_num())**2,y)
 def binary(x,y):return mean(F.binary_cross_entropy_with_logits(x,y.nan_to_num(),reduction='none'),y)
 def diff(x):return x[...,aidx]-x[...,bidx]
 l0=binary(q,y)
 l1=mse(diff(p),diff(y))
 l2=mse(a[...,0],(aux[...,0]-stats[0])/stats[1])
 l3=binary(a[...,1],aux[...,1])
 l4=mse(delta(h[...,1]),g[...,0]/stats[2])
 l5=mse(delta(h[...,2]),g[...,1]/stats[3])
 return l0+.65*l1+.22*l2+.18*l3+.16*l4+.12*l5
def checks(net,b,st):
 x,y,c,a,g=b;h,o=net(x,c);p=h[...,0].sigmoid()
 def rm(v):
  ok=torch.isfinite(v)
  return float(v[ok].mean())if ok.any()else None
 return dict(brier=rm((p-y)**2),pairMAE=rm((pair(p)-pair(y)).abs()),netMAE=rm((o[...,0]*st[1]+st[0]-a[...,0]).abs()),deathBrier=rm((o[...,1].sigmoid()-a[...,1])**2),growthMAE=rm((delta(h[...,1])*st[2]-g[...,0]).abs()))
def dataset(k):
 with np.load(U/f'tensors/{k}-network.npz',allow_pickle=False)as f:return {n:f[n]for n in f.files}
def train(k,epochs,nseed,batch):
 dev='cuda';torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 torch.backends.cuda.matmul.allow_tf32=False;torch.cuda.reset_peak_memory_stats()
 D=dataset(k);Dv=dataset('development')if k=='fit'else D
 mu,sd=scale(D['x']);m=mu.size;w=D['a'][...,0];v=D['g']
 stats=[float(np.nanmean(w)),max(.1,float(np.nanstd(w))),*[max(.1,float(np.nanstd(v[:,:,i])))if np.isfinite(v[:,:,i]).any()else 1. for i in range(2)]]
 def arrays(v,arm):
  return [torch.as_tensor(z,device=dev)for z in [mask(normalize(v['x'],(mu,sd)),arm),v['y'],v['c'],v['a'],v['g']]]
 params=[];audit={};traces=[]
 start=time.monotonic()
 ai,bi=torch.triu_indices(4,4,1,device=dev)
 for arm in ARMS[1:]:
  tr=arrays(D,arm);va=arrays(Dv,arm);n=len(tr[0])
  for s in SEEDS[:nseed]:
   path=U/f'models/{k}/{arm}-{s}.npz'
   if path.exists():
    row=read(path.with_suffix('.json'));assert row['model']==bind(path)
   else:
    clock=time.monotonic();torch.manual_seed(s);model=Shared(m).to(dev)
    optim=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.008,foreach=False)
    trace=[];perms=[];ev0=torch.cuda.Event(enable_timing=True);ev1=torch.cuda.Event(enable_timing=True);ev0.record()
    for epoch in range(epochs):
     model.train();losses=[]
     order=rng('paired',k,s,epoch).permutation(n);perms.append(sha(order.tobytes()))
     lr=.0008*(.25+.75*.5*(1+math.cos(math.pi*epoch/max(1,epochs-1)))) if epochs>3 else .0008
     optim.param_groups[0]['lr']=lr
     for ids0 in range(0,n,batch):
      ids=torch.as_tensor(order[ids0:ids0+batch],device=dev);optim.zero_grad(set_to_none=True)
      l=loss(model,[z[ids]for z in tr],stats,ai,bi);l.backward();nn.utils.clip_grad_norm_(model.parameters(),1.0)
      optim.step();losses.append(l.detach())
     model.eval()
     with torch.inference_mode():
      for role,b in [('train',tr),('development'if k=='fit'else 'pilot',va)]:
       r=checks(model,b,stats)
       trace.append(dict(arm=arm,seed=s,epoch=epoch+1,role=role,lr=lr,loss=float(torch.stack(losses).mean()),**r))
    ev1.record();torch.cuda.synchronize();ms=ev0.elapsed_time(ev1)
    z={name:t.detach().cpu().numpy()for name,t in model.state_dict().items()};assert all(np.isfinite(x).all()for x in z.values())
    with torch.inference_mode():h,a=model(tr[0][:8],tr[2][:8])
    buf=io.BytesIO()
    np.savez_compressed(buf,**z,mu=mu,sd=sd,stats=np.array(stats),sample=h.cpu().numpy(),auxiliary=a.cpu().numpy())
    put(path,buf.getvalue())
    row=dict(arm=arm,seed=s,epochs=epochs,lr='cosine .0008 to .0002',batch=batch,parameters=sum(p.numel()for p in model.parameters()),order=sig(perms),model=bind(path),trace=trace,gpu_ms=ms,peak=torch.cuda.max_memory_allocated(),wall=time.monotonic()-clock)
    put(path.with_suffix('.json'),row)
   assert row['epochs']==epochs and row['batch']==batch
   assert audit.setdefault(s,row['order'])==row['order']
   params.append(row['model']);traces+=row['trace']
   update(k+'-net',len(params),nseed*3,start)
 tab('curve-'+k,traces)
 put(U/f'models/{k}/index.json',dict(arm=ARMS[1:],seeds=SEEDS[:nseed],models=params,torch=str(torch.__version__),device=torch.cuda.get_device_name(),source=bind(U/f'tensors/{k}-network.npz'),library=bind(U/f'library/{k}.gz'),pressure=fh(X/f'pressure-{k}.json'),stats=stats))
if __name__=='__main__':
 with job():train(sys.argv[1],*map(int,sys.argv[2:]))
