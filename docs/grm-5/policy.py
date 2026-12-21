from machine import *
import torch
from torch import nn
import torch.nn.functional as Fnn
torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
torch.backends.cuda.matmul.allow_tf32=False
GNUM=len(DOMAIN);SIZE=180+2*(K+1)+10+6+16
def makeX(vis,mem,t):
 # recurrent policy observes its previous two instructions, stack pointer and value type / comparisons
 u,b,_=vis.shape
 x=np.zeros((u,b,SIZE),np.float32);x[:,:,:180]=vis
 a=x.reshape(-1,SIZE);i=np.arange(u*b)
 off=180
 for z,n,weight in zip(mem,[K+1,K+1,10,6],[1.4,1.,1.,.6]):
  a[i,off+z.reshape(-1).astype(int)]=weight;off+=n
 a[i,off+np.minimum(15,np.broadcast_to(t,(u,b)).reshape(-1))]=.65
 return x
def maskof(mem,focus,budget):
 sp=mem[2].reshape(-1);ctx=mem[3].reshape(-1)
 legal=np.ones((len(sp),K),bool)
 legal[:,5:10]=focus.reshape(-1,1)
 legal[sp<1,10:OP['limit']]=False;legal[sp<2,PREFIX[3]:PREFIX[4]]=False
 legal[sp<1,OP['dup']]=False;legal[sp<2,OP['swap']]=False
 legal[sp<1,OP['sumSubset']:END]=False;legal[ctx<2,END]=False
 if budget==0:legal[:,:10]=False
 return legal
def answer_ids(y):
 return np.where(y==INF,128,np.where(y==-1,129,np.where((y==np.floor(y))&(y>=0)&(y<128),y,-100))).astype('int64')
def decode(z):return np.where(z==128,INF,np.where(z==129,-1,z))
def matches(y,ans,fail):return (abs(y-ans)<1e-9)&(fail==0)
class Net(nn.Module):
 def __init__(self,arm,seeds):
  super().__init__();self.arm=arm;self.seeds=seeds;self.m=len(seeds)
  self.route=arm[0];self.V=arm[1]=='V'
  self.a=0 if self.route=='N'else K+(GNUM if self.route=='D'else 0)
  dims=[180,112,78,NANS]if not self.a else [SIZE,72,64,self.a+NANS]
  for j,(i,o)in enumerate(zip(dims,dims[1:])):
   w=torch.stack([torch.randn(i,o,generator=torch.Generator().manual_seed(int(s)*13+j))*math.sqrt(1.7/i)for s in seeds])
   self.register_parameter('w'+str(j),nn.Parameter(w));self.register_parameter('b'+str(j),nn.Parameter(torch.zeros(len(seeds),1,o)))
 def forward(self,x):
  for j in range(3):
   x=torch.baddbmm(getattr(self,'b'+str(j)),x,getattr(self,'w'+str(j)))
   if j<2:x=Fnn.silu(x)
  return x
 def params(self):return sum(p.numel()for p in self.parameters())//self.m
 def head(self,x):
  return self(x)[:,:,self.a:]
def tensor(a):return torch.as_tensor(a)
def soft(z,y):
 return Fnn.cross_entropy(z.flatten(0,1),y.flatten(),reduction='none').reshape(y.shape)
def ce(net,x,labels,legal,y=None,weight=None):
 out=net(tensor(x));mask=tensor(legal.reshape(*labels.shape,K))
 v=out[:,:,:K].masked_fill(~mask,-1e5)
 t=tensor(labels.astype('int64'))
 if net.route=='D':
  g=GROUP[labels];w=tensor(g);ar=tensor(GROUP)==w.unsqueeze(-1)
  arg=soft(v.masked_fill(~ar,-1e5),t)
  group=out[:,:,K:K+GNUM].masked_fill(~torch.stack([mask[:,:,a:b].any(-1)for a,b in zip(PREFIX,PREFIX[1:])],2),-1e5)
  cost=arg+soft(group,w)
 else:cost=soft(v,t)
 if weight is None:
  loss=cost.mean(1).sum()
  if y is not None:loss+=.12*(soft(out[:,:,net.a:],tensor(answer_ids(y)))*(t==END)).mean(1).sum()
 else:
  loss=(cost*tensor(weight)).sum()/labels.shape[1]
 return loss
def choose(net,pred,legal,rng,sample,permutation):
 scores=pred[:,:K].copy();scores[~legal]=-1e6
 if sample:scores+=rng.gumbel(size=scores.shape)
 if net.route=='D':
  z=pred[:,K:K+GNUM].copy()
  if sample:z+=rng.gumbel(size=z.shape)
  z[~np.logical_or.reduceat(legal,PREFIX[:-1],axis=1)]=-1e6
  bind=z.argmax(1)
  scores[bind[:,None]!=GROUP]=-1e6
  return scores.argmax(1)
 # candidate score is an inner product with the descriptor-specific output column. Canonical tie break.
 order=permutation
 vals=scores[:,order];mx=vals.max(1)
 return (scores==mx[:,None]).argmax(1)
def terminal(head):
 z=head.argmax(1);prob=1/np.exp(head-head.max(1,keepdims=True)).sum(1)
 return decode(z),prob
@torch.no_grad()
def rollout(net,features,data,idx,budget,steps=128,mode='',rng=None,record=False,shuffle=0):
 # idx is [seeds,batch], sharing the deterministic external facts only after a paid lookup.
 m,b=idx.shape;size=m*b
 vm=VM(*data.take(idx.reshape(-1)),budget,intervene=mode,salt=34567+shuffle)
 logs=[];tr=[];enum=0;en_s=0;order=np.random.default_rng(5119+shuffle).permutation(K)
 for t in range(steps):
  if vm.done.all():break
  if net.route=='N':
   z=net(tensor(features)).numpy().reshape(size,NANS)
   v,prob=terminal(z);vm.first=v;vm.firstprob=prob;vm.ans=v;vm.conf=prob;vm.done[:]=1;vm.cost[:,5]=2
   break
  mem=(vm.last,vm.prev,vm.sp,vm.context)
  x=makeX(features,mem,t);pred=net(tensor(x)).numpy().reshape(size,-1)
  direct,prob=terminal(pred[:,net.a:])
  if t==0:vm.first=direct;vm.firstprob=prob
  tick=time.perf_counter()
  legal=maskof(mem,vm.q[:,2]>=0,budget)
  if net.route=='C':enum+=int(legal[~vm.done].sum())
  choice=choose(net,pred,legal,rng,rng is not None,order)
  if net.route=='C':en_s+=time.perf_counter()-tick
  if rng is not None:logs.append((x,choice.reshape(m,b),legal,~vm.done.copy()))
  if record:tr.append(np.where(vm.done,-1,choice).astype(np.int8))
  vm.step(choice,direct,prob)
  # Repeating identical THINK states without updating a register is a non-progress cycle.
  if t>=16:
   loop=(vm.last==OP['think'])&(vm.prev==vm.last)&~vm.done
   vm.error(np.flatnonzero(loop),10)
 vm.finish();vm.enum=enum;vm.en_s=en_s
 vm.paths=np.stack(tr,1)if tr else np.empty((size,0),np.int8)
 return vm,logs
def gradient(net,v,logs,y):
 # two stochastic rollouts per question; no teacher labels.
 m=net.m;b=len(y[0])//2
 reward=matches(y.flatten(),v.ans,v.fail).astype('f').reshape(m,2,b)
 advantage=(reward-reward[:,::-1]).reshape(m,2*b)
 xs,tg,ms,live=zip(*logs)
 x=np.concatenate(xs,1);labels=np.concatenate(tg,1)
 visible=np.concatenate([a.reshape(m,b*2,K)for a in ms],1)
 w=np.concatenate([advantage*a.reshape(m,-1)for a in live],1)
 loss=ce(net,x,labels,visible,weight=w)*len(logs)
 return loss,float(reward.mean()),float((advantage!=0).mean())
def load(arm,path):
 ck=torch.load(path,map_location='cpu',weights_only=True)
 assert ck['arm']==arm
 n=Net(arm,ck['seeds']);n.load_state_dict(ck['state']);return n.eval().requires_grad_(False)
