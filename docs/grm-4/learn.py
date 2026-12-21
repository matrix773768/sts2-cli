from domain import *
import torch
from torch import nn
torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
torch.backends.cuda.matmul.allow_tf32=False
ENG=[1223,1997,2333,3079,5101,7193,9037]
FAMS=['actor','strike','guard','exhaust-block','exhaust-hit','gain','other','relay']
def teach(g,ctx):
 # only for anonymous single-entity data and post-score interventions
 kind,p,ex,w,phase,op,opp,once=g
 t,ph,foreign,live,left,n=ctx
 if t==-1:return 2*(n if p==6 else p)+ex
 if w!=t or phase!=ph or foreign!=opp or not live or (once and not left):return 0
 return op+once*4
def dataset(size,seed):
 # one queried step per independent anonymous input stream; prefix summarized by remaining capacity
 rng=random.Random(seed);ri=rng.randrange;pick=rng.choice
 z=[]
 for f,level in itertools.product(range(8),range(4)):
  for i in range(size//32):
   m=min(level,2);wide=[9,40,99][m]
   amount=ri(1,wide+1);length=1 if not m else ri(1,5 if m==1 else 10)
   q=ri(length);prior=0;dead=0
   if f==0:
    p=pick([0,1,2,3,4,5,7]if not m else list(range(10)))
    g=cardgram(p,ri(2));ctx=(-1,0,0,1,1,ri(4))
   else:
    w,o=[None,(0,1),(1,1),(2,2),(2,3),(3,3),(4,1),(5,4)][f]
    if m and f in (3,4,7)and ri(2):w=6 if f!=7 else 5
    if m and f==5 and ri(2):w,o=5,2
    if ri(9)==0:
     g=pick([INERT,(4,*INERT[1:]),cardgram(ri(10),ri(2))])
    else:
     typ=pick([2,2,2,3,4])if m else (3 if f==4 else 2)
     g=(typ,0,0,w,int(w>=2)if not m or ri(4)else ri(2),o,ri(2)if m else 0,ri(2)if m else 0)
    t=w if ri(3)else ri(10);ph=g[4]if ri(5)else 1-g[4];rel=g[6]if ri(4)else 1-g[6]
    if level>=2:prior=int(q>0 and ri(2));dead=int(ri(5)==0)
    ctx=(t,ph,rel,1-dead,1-int(g[-1]and prior),0)
   z.append((*g,*ctx,teach(g,ctx),amount,length,q,prior,dead))
 return np.asarray(z,np.int16)
def features(z):
 g=np.zeros((len(z),64),np.float32);rows=np.arange(len(z))
 for j,off in [(0,0),(1,5),(3,15),(5,26),(8,36),(13,47)]:
  g[rows,z[:,j]+off+int(j in (3,8))]=1.
 g[:,31:35]=z[:,[2,4,6,7]];g[:,51:55]=z[:,9:13]
 return g
class Net(nn.Module):
 def __init__(self,seeds):
  super().__init__()
  for j,(i,o)in enumerate([(36,64),(92,96),(96,64),(64,29)]):
   a=[torch.randn(i,o,generator=torch.Generator().manual_seed(s*11+j))*math.sqrt(1.6/i)for s in seeds]
   self.register_parameter('w'+str(j),nn.Parameter(torch.stack(a)))
   self.register_parameter('b'+str(j),nn.Parameter(torch.zeros(len(a),1,o)))
 def layer(self,x,j):
  return torch.baddbmm(getattr(self,'b'+str(j)),x,getattr(self,'w'+str(j)))
 def encode(self,x):return torch.tanh(self.layer(x[:,:,:36],0))
 def forward(self,x):
  h=torch.cat([self.encode(x),x[:,:,36:]],2)
  h=torch.nn.functional.silu(self.layer(h,1))
  return self.layer(torch.nn.functional.silu(self.layer(h,2)),3)
def targets(z):return (z[:,14]+(z[:,8]>=0)*20).astype(np.int64)
def masked(logits,x):
 a=x[:,:,36]>0
 return torch.cat((logits[:,:,:20].masked_fill(~a[:,:,None],-1e5),logits[:,:,20:].masked_fill(a[:,:,None],-1e5)),2)
def snapshot(net,opt,stage,streak,prev,step):
 d=dict(net=net.state_dict(),opt=opt.state_dict(),stage=stage.tolist(),streak=streak.tolist(),prev=prev.tolist(),step=step)
 buf=io.BytesIO();torch.save(d,buf);return buf.getvalue()
def fit(pilot=False,restore=None):
 tag='pilot'if pilot else 'train';root=OUT/tag
 seeds=ENG if pilot else SEEDS;N=7;total=768 if pilot else 12288
 n=16384 if pilot else 262144;period=128 if pilot else 256
 t=time.perf_counter();train=dataset(n,1898 if pilot else 87027);val=dataset(4096 if pilot else 16384,6701 if pilot else 87029)
 print('encoding',now(),(n+len(val))/(time.perf_counter()-t))
 if not restore:savearr(root/'pool.npz',train=train,dev=val)
 r=n//32;BATCH=256
 net=Net(seeds).cuda()
 opt=torch.optim.AdamW(net.parameters(),lr=.003,weight_decay=.01,fused=True)
 x=torch.tensor(features(train),device='cuda');y=torch.tensor(targets(train),device='cuda')
 vx=torch.tensor(features(val),device='cuda')[None].expand(N,-1,-1)
 vy=torch.tensor(targets(val),device='cuda')
 stage=np.zeros((N,8),int);streak=stage.copy();prev=stage.astype(float);first=0
 if restore:
  d=torch.load(root/f'ckpt{restore}.pt',weights_only=True);net.load_state_dict(d['net']);opt.load_state_dict(d['opt'])
  stage,streak,prev=map(np.array,[d['stage'],d['streak'],d['prev']]);first=d['step']
 checks=[];perf=[];losses=[];interval=period
 for startstep in range(first,total,interval):
  torch.cuda.synchronize();t=time.perf_counter()
  ranges=np.arange(8)[None,None,:,None]*4
  rr=np.stack([np.random.default_rng(s*100000+startstep).integers(0,r*8,(interval,8,32))for s in seeds])
  pick=rr//r
  table=np.array([[0]*8,[0]*4+[1]*4,[0,0,1,1,2,2,3,3]])
  idx=torch.as_tensor((((ranges+table[stage[:,None,:,None],pick])*r)+rr%r).reshape(N,interval,BATCH).transpose(1,0,2).copy(),device='cuda')
  lr=.003*(.1+.9*(1+math.cos(math.pi*startstep/total))/2)
  opt.param_groups[0]['lr']=lr;ls=[]
  for i in range(interval):
   ix=idx[i];xx=x[ix];yy=y[ix]
   z=masked(net(xx),xx)
   loss=nn.functional.cross_entropy(z.reshape(-1,29),yy.flatten())*N
   opt.zero_grad(set_to_none=True);loss.backward();opt.step();ls.append(loss.detach())
  with torch.no_grad():
   logits=masked(net(vx),vx)
   scores=(logits.argmax(-1)==vy).reshape(N,8,4,-1).float().mean(-1).cpu().numpy()
   avg=float(torch.stack(ls).mean().cpu())/N;assert math.isfinite(avg)and torch.isfinite(logits).all()
  end=startstep+interval;took=time.perf_counter()-t;perf.append(dict(step=end,sec=took,hz=interval/took,peak=torch.cuda.max_memory_allocated(),loss=avg,**guard(gpu=end%(period*4)==0)))
  if pilot or end%1024==0:print(tag,end,round(interval/took),round(avg,6),np.bincount(stage.flatten()),round(float(scores.mean()),6),flush=True)
  for si,s in enumerate(seeds):
   for f,fam in enumerate(FAMS):
    a=stage[si,f];v=scores[si,f];acc=float(v[:(4 if a==2 else a+1)].mean())
    checks.append(dict(seed=s,step=end,family=fam,stage=a,base=v[0],condition=v[1],stream=v[2:].mean(),mastery=acc,lr=lr,loss=avg))
    streak[si,f]=streak[si,f]+1 if acc>=.98 else 0
    # compare same development level only
    if a and prev[si,f]-acc>.01:stage[si,f]-=1
    elif a<2 and streak[si,f]>=2:stage[si,f]+=1
    if a!=stage[si,f]:streak[si,f]=0;prev[si,f]=0
    else:prev[si,f]=acc
  if end in [total-period*2,total]or (not pilot and end%3072==0):
   if not restore:put(root/f'ckpt{end}.pt',snapshot(net,opt,stage,streak,prev,end))
 if restore:
  other=torch.load(root/f'ckpt{total}.pt',weights_only=True)
  assert all(torch.equal(v,other['net'][k])for k,v in net.state_dict().items()) and stage.tolist()==other['stage']
  put(tag+'-resume.json',dict(restored=restore,identical=total,params=sum(p.numel()for p in net.parameters())//N))
 else:
  tab(tag+'-checks',checks);tab(tag+'-timing',perf)
  put(tag+'-freeze.json',dict(ckpt=fh(root/f'ckpt{total}.pt'),updates=total,seeds=seeds,dev=float(scores.mean()),params=sum(p.numel()for p in net.parameters())//N))
class API:
 def __init__(self,cache,index):self.cache=cache;self.i=index
 def encode(self,g):return self.cache.vectors[g][self.i]
 def act(self,g,n):return self.cache.best[g,-1,0,0,1,1,n][self.i]
 def respond(self,g,*args):return self.cache.best[(g,*args,0)][self.i]
class Frozen:
 def __init__(self,pilot=False,reverse=False):
  tag='pilot'if pilot else 'train';lock=read(tag+'-freeze.json')
  file=OUT/tag/('ckpt%d.pt'%lock['updates']);assert fh(file)==lock['ckpt']
  net=Net(lock['seeds']);net.load_state_dict(torch.load(file,map_location='cpu',weights_only=True)['net'])
  self.net=net.eval().requires_grad_(False)
  self.best={};self.prob={};self.vectors={};self.rev=reverse
  self.apis=[API(self,i)for i in range(7)]
 @torch.no_grad()
 def prepare(self,scenes):
  todo=sorted({v.grammar for a in scenes for v in a.units}-set(self.vectors),reverse=self.rev)
  if not todo:return
  keys=[(g,*ctx)for g in todo for ctx in itertools.chain(((-1,0,0,1,1,n)for n in range(4)),((*t,0)for t in itertools.product(range(10),range(2),range(2),range(2),range(2))))]
  z=np.array([[*k[0],*k[1:]]for k in keys])
  x=torch.from_numpy(features(z))[None].expand(7,-1,-1)
  y=masked(self.net(x),x);p=y.double().softmax(-1).numpy().transpose(1,0,2)
  assert np.isfinite(p).all()and np.max(abs(p.sum(-1)-1))<1e-12
  r=y.argmax(-1).numpy().T.tolist()
  for i,key in enumerate(keys):
   j=0 if key[1]<0 else 20
   self.best[key]=tuple(v-j for v in r[i]);self.prob[key]=p[i,:,j:20 if j==0 else 29].copy()
  for i,v in enumerate(self.net.encode(x[:,::164,:]).numpy().transpose(1,0,2)):self.vectors[todo[i]]=v.copy()
if __name__=='__main__':
 pilot=sys.argv[1]=='pilot'
 if not pilot:assert read('plan.json')['tier']=='L+'
 with job(sys.argv[1]):fit(pilot,int(sys.argv[2])if len(sys.argv)>2 else None)
