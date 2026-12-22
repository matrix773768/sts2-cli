"""Same batch stream, initialization and parameter count. No mutable test selection."""
from db import *
from brfeatures import DIM,scale,mask,normalize
from dold import load,score
import brpolicy as bp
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

EPOCHS=(1,3,5,10,20)
def role(inner):
 a=load()
 if not inner:return a,load('development')
 assert lock('split')['seedDigest']==sig(a['seeds'])
 val=a['seeds'][:2048][np.asarray(lock('split')['inner'])==0];ix=np.isin(a['seeds'],val)
 assert len(val)==410
 return {k:v[~ix]for k,v in a.items()},{k:v[ix]for k,v in a.items()}
def run(section):
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 torch.backends.cuda.matmul.allow_tf32=False;torch.cuda.reset_peak_memory_stats()
 a,b=role(section=='inner');mu,sd=scale(a['x'])
 w=a['a'][...,0];v=a['g'];st=[float(np.nanmean(w)),float(np.nanstd(w)),*[float(np.nanstd(v[:,:,i]))for i in range(2)]]
 def make(d,r):return [torch.as_tensor(z,device='cuda')for z in [mask(normalize(d['x'],(mu,sd)),r),d['y'],d['c'],d['a'],d['g']]]
 ai,bi=torch.triu_indices(4,4,1,device='cuda')
 t0=time.monotonic();index=[]
 for arm in ['X','M']:
  tr=make(a,arm);va=make(b,arm)
  for s in (SEEDS[:1]if section=='pilot'else SEEDS):
   folder=U/f'retrain/{section}/{arm}-{s}';end=folder/'end.json'
   if end.exists():
    row=read(end)
    for p in row['snapshots']:assert bind(U/p['path'])==p
   else:
    clock=time.monotonic();torch.manual_seed(s);model=Shared(mu.size).to('cuda')
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.008,foreach=False)
    trace=[];perms=[];snapshots=[];drift=None
    for ep in range(20):
     model.train()
     order=old.rng('paired','fit',s,ep).permutation(len(tr[0]));perms.append(sha(order.tobytes()))
     opt.param_groups[0]['lr']=.0008*(.25+.75*.5*(1+math.cos(math.pi*ep/19)))
     for start in range(0,len(order),64):
      ix=torch.as_tensor(order[start:start+64],device='cuda');opt.zero_grad(set_to_none=True)
      l=loss(model,[z[ix]for z in tr],st,ai,bi);l.backward();nn.utils.clip_grad_norm_(model.parameters(),1.0);opt.step()
     if ep+1 not in EPOCHS:continue
     model.eval()
     with torch.inference_mode():
      for role0,arr in [('train',tr),('internal' if section=='inner'else 'development',va)]:trace.append(dict(epoch=ep+1,section=section,arm=arm,seed=s,role=role0,**checks(model,arr,st)))
     z={name:t.detach().cpu().numpy()for name,t in model.state_dict().items()}
     if ep==19 and section!='inner':
      src=P/f'models/fit/{arm}-{s}.npz';assert sig(perms)==read(src.with_suffix('.json'))['order']
      with np.load(src)as m:drift=max(float(abs(m[k]-x).max())for k,x in z.items())
      assert drift<1e-5,drift
     buf=io.BytesIO();np.savez_compressed(buf,**z,mu=mu,sd=sd,stats=np.asarray(st))
     dest=folder/f'epoch-{ep+1}.npz';put(dest,buf.getvalue());snapshots.append(bind(dest))
    torch.cuda.synchronize()
    row=dict(arm=arm,seed=s,snapshots=snapshots,trace=trace,order=sig(perms),weightMax=drift,wall=time.monotonic()-clock,peak=torch.cuda.max_memory_allocated(),torch=str(torch.__version__),device=torch.cuda.get_device_name())
    put(end,row)
   index.append(row);update('neural-'+section,len(index),2 if section=='pilot'else 10,t0)
 tab('learning-'+section,[z for r in index for z in r['trace']])
 put(U/f'retrain/{section}/index.json',index)
 rows=[];best={}
 for arm in ('X','M'):
  by={}
  for ep in EPOCHS:
   def calc(d):
    probs=[]
    for r in index:
     if r['arm']!=arm:continue
     with np.load(U/r['snapshots'][EPOCHS.index(ep)]['path'])as z:
      x=mask(normalize(d['x'],(z['mu'],z['sd'])),arm).astype(float)
      probs.append(bp.probability(bp.forward(x,z)[...,0]))
    return score(np.mean(probs,0),d['y'])
   for name,d in [('training',a),('internal' if section=='inner'else 'development',b)]:
    res=calc(d);rows.append(dict(arm=arm,epoch=ep,split=name,**res))
    if name=='internal':by[ep]=res['brier']
  if by:best[arm]=min(by,key=by.get)
 if best:tag('early',dict(criterion='internal ensemble Brier minimum, earlier ties',epochs=best,index=bind(U/f'retrain/{section}/index.json')))
 tab('epochs-'+section,rows);print(section,best,[r['weightMax']for r in index],torch.cuda.max_memory_allocated())
if __name__=='__main__':
 with job():run(sys.argv[1])
