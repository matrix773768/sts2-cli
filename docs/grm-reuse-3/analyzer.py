"""Equivariant numerical inference. Forward paths accept public fields only, never a formula or a family."""
from base import *
from settings import *
import torch
from torch import nn
import torch.nn.functional as F
DEV='cuda'
def setup(key=9461):
 torch.set_num_threads(1)
 torch.use_deterministic_algorithms(True)
 torch.backends.cuda.matmul.allow_tf32=False
 torch.backends.cudnn.allow_tf32=False
 torch.manual_seed(key);random.seed(key);np.random.seed(key%2**32)
 assert torch.cuda.is_available()
 torch.cuda.reset_peak_memory_stats()
def sync():
 torch.cuda.synchronize();return time.perf_counter()
def tensor(d):
 return {k:torch.as_tensor(a,device=DEV,dtype=torch.long if k in ('links','which','parent','col')else torch.float32)for k,a in d.items()}
def cpu(t):return t.detach().cpu().numpy()
def digest(net):
 h=hashlib.sha256()
 for k,t in net.state_dict().items():h.update(k.encode());h.update(cpu(t).tobytes())
 return h.hexdigest()
def mlp(a,b,c,norm=False):
 return nn.Sequential(nn.Linear(a,b),nn.SiLU(),nn.Linear(b,c),nn.LayerNorm(c)if norm else nn.Identity())
def gather(x,index):
 # Each batch element uses its own set of indices.
 return x.gather(1,index.reshape(len(x),-1,1).expand(-1,-1,x.shape[-1])).reshape(*index.shape,x.shape[-1])
def edges(x,y,parent=None,col=None):
 if parent is None:
  z=torch.zeros_like(x);return z,z,z
 ok=parent>=0
 d=(torch.arange(8,device=x.device)==col[:,:,None])&ok[:,:,None]
 dx=(x-gather(x,parent.clamp_min(0)))/9.
 dy=(y-y.gather(1,parent.clamp_min(0)))
 return d.float(),d*dx,d*(torch.sign(dy)*torch.log1p(dy.abs())/4.)[:,:,None]
class Analyzer(nn.Module):
 def __init__(self,w=DIMS[0],h=DIMS[1]):
  super().__init__()
  self.w=w;self.h=h
  self.cell=mlp(20,w,w)
  self.attn=nn.Linear(w,2)
  self.col=mlp(3*w,128,h,True)
  self.row=mlp(3*w,128,h,True)
  self.cv=nn.Linear(h,w);self.cr=nn.Linear(h,w);self.cx=nn.Linear(w,w)
  self.step=nn.Sequential(nn.SiLU(),nn.Linear(w,w),nn.LayerNorm(w))
  self.glob=mlp(h*2,160,h,True)
  self.pair=mlp(3*h+6,208,h,True)
  self.role=mlp(h,64,1);self.group=mlp(h,64,3)
  self.peer=nn.Linear(h,48);self.value=mlp(4,32,48)
  self.qry=mlp(2*h+48+6,192,h,True)
  self.effect=mlp(h,64,5);self.joint=mlp(4*h,192,2)
  self.compare=mlp(4*h+6,192,5)
 def pool(self,c):
  a,b=self.attn(c).unbind(-1)
  def stat(d,w):
   return torch.cat([c.mean(d),c.amax(d),(c*w.softmax(d).unsqueeze(-1)).sum(d)],-1)
  return self.col(stat(1,a)),self.row(stat(2,b))
 def encode(self,x,y,parent=None,col=None,depth=1):
  n,m,_=x.shape
  xx=x/9.;z=(x-x.mean(1,keepdim=True))/3
  y0=y-y.mean(1,keepdim=True);std=(y0.square().mean(1,keepdim=True)+.25).sqrt()
  zy=(y0/std).clamp(-5,5)
  ly=torch.log1p(y)/4
  l=(ly-ly.mean(1,keepdim=True))*2.
  def wide(u):return u[:,:,None].expand_as(x)
  k=wide(zy);b=wide(ly);v=wide(y)
  field=torch.stack([xx,z,xx.square(),k,b,wide(l),wide((y==0).float()),(x==0).float(),
   (x==v).float(),z*k,z*wide(l),z*wide((y==0).float()),(v-x)/(v+x+1),((v%x.clamp_min(1)==0)&(x>0)&(v>0)).float(),
   (z.square()-1)*k,wide(torch.log1p(std).expand(-1,m)/4.),torch.full_like(x,math.log1p(m)/5.),*edges(x,y,parent,col)],-1)
  c=self.cell(field)
  for _ in range(depth):
   a,r=self.pool(c)
   c=c+self.step(self.cx(c)+self.cv(a)[:,None]+self.cr(r)[:,:,None])
  a,r=self.pool(c);g=self.glob(torch.cat([a.mean(1),r.mean(1)],-1))
  # Low-order cross moments of visible cells. i and j keep distinct roles.
  def prod(q,t):return torch.bmm(q.transpose(1,2),t)/m
  pairf=torch.stack([prod(z,z),prod(z,z*k),prod(z,z*wide(l)),prod(z,z*(v==0)),
     prod(z,z.square()*k),prod(z.square(),z*k)],-1)
  u=a[:,:,None,:].expand(-1,-1,8,-1);v=a[:,None,:,:].expand(-1,8,-1,-1)
  p=self.pair(torch.cat([u,v,u*v,pairf],-1))
  return a,p,r,g
 def syntax(self,reprs):
  a,p,_,_=reprs
  return self.role(a).squeeze(-1),self.group(p)
 def intervention(self,reprs,bg,which,new):
  a,p,r,g=reprs;n,q,_=which.shape
  v=gather(a,which)
  other=p.reshape(n,64,-1)
  link=gather(other,which[:,:,0]*8+which[:,:,1])
  bv=bg/9.;feat=self.value(torch.stack([bv,bv.square(),(bg==0).float(),(bg>4).float()],-1))
  context=gather(self.peer(p).flatten(2),which).view(n,q,2,8,48)
  context=(context*feat[:,:,None]).mean(3)
  x0=bg.gather(2,which)/9.;x1=new/9.;dx=x1-x0
  numeric=torch.stack([x0,x1,dx,dx.abs(),(x0==0).float(),(x1==0).float()],-1)
  e=self.qry(torch.cat([v,context,g[:,None,None].expand_as(v),numeric],-1))
  logits=self.effect(e)
  interaction=self.joint(torch.cat([e[:,:,0],e[:,:,1],link,g[:,None].expand(-1,q,-1)],-1))
  return logits,interaction
 def compare_pairs(self,reprs,x,y,links):
  a,p,r,g=reprs
  i,j,h=links.unbind(-1)
  s=gather(x,i);t=gather(x,j)
  d=abs(s-t)/9.
  ys=y.gather(1,i);yt=y.gather(1,j)
  f=torch.stack([s.gather(2,h.unsqueeze(2)).squeeze(-1)/9.,t.gather(2,h.unsqueeze(2)).squeeze(-1)/9.,
   torch.log1p(ys)/4,torch.log1p(yt)/4,d.mean(-1),(d>0).float().mean(-1)],-1)
  return self.compare(torch.cat([gather(r,i),gather(r,j),gather(a,h),g[:,None].expand(-1,i.size(1),-1),f],-1))
 def forward(self,x,y,parent,col,bg,which,new,links):
  z=self.encode(x,y,parent,col)
  return (*self.syntax(z),*self.intervention(z,bg,which,new),self.compare_pairs(z,x,y,links))
FIELDS='x y parent col bg which new links'.split()
def forward(net,b):return net(*(b[k]for k in FIELDS))
def slog(x):return x.sign()*torch.log1p(x.abs())
def unslog(x):return x.sign()*torch.expm1(x.abs().clamp_max(8.8))
def dec(z):
 a,b,q,c,p=z
 d=q[...,:3].softmax(-1)
 return dict(active=a.sigmoid(),pair=b.sigmoid(),prob=d,delta=unslog(q[...,3]),amp=unslog(q[...,4].relu()),joint=unslog(c[...,0]),joint_p=c[...,1].sigmoid(),cmp=p)
def synloss(a,b,y):
 active=y['active'];p=y['pair']
 role=F.binary_cross_entropy_with_logits(a,active)
 leaf=F.binary_cross_entropy_with_logits(b[...,0],p[...,0],pos_weight=a.new_full((),8.))
 link=F.binary_cross_entropy_with_logits(b[...,2],p[...,2],pos_weight=a.new_full((),8.))
 direction=(F.binary_cross_entropy_with_logits(b[...,1],p[...,1],reduction='none')*p[...,0]).sum()/p[...,0].sum().clamp_min(1)
 return role+.32*leaf+.13*link+.12*direction
def objective(out,b):
 a,p,q,c,e=out
 y=b['change'];eff=y[...,:2];ix=y[...,2]
 sign=(eff.sign()+1).long()
 ce=F.cross_entropy(q[...,:3].reshape(-1,3),sign.flatten())
 mag=(F.smooth_l1_loss(q[...,3],slog(eff),reduction='none')+.35*F.smooth_l1_loss(q[...,4],slog(eff).abs(),reduction='none'))
 mag=(mag*(1.+2*(eff!=0).float())).mean()
 joint=(F.smooth_l1_loss(c[...,0],slog(ix),reduction='none')*(1.+4*(ix!=0).float())).mean()
 joint=joint+.3*F.binary_cross_entropy_with_logits(c[...,1],(ix!=0).float())
 a0=b['cmp'];valid=a0[...,0]
 labels=slog(a0[...,1:]);inform=(a0[...,3:].abs().sum(-1)>0)&(a0[...,1:3].sum(-1)<=a0[...,3:].abs().sum(-1))
 per=F.smooth_l1_loss(e[...,:4],labels,reduction='none').mean(-1)+.4*F.binary_cross_entropy_with_logits(e[...,4],inform.float(),reduction='none')
 pair=(per*valid).sum()/valid.sum().clamp_min(1)
 weak=synloss(a,p,b)
 loss=ce+.26*mag+.18*joint+.25*pair+.48*weak
 return loss,torch.stack([loss,ce,mag,joint,pair,weak]).detach()
class Adapter(nn.Module):
 def __init__(self,h=DIMS[1]):
  super().__init__()
  self.variable=mlp(h*2,64,1);self.pairs=mlp(h*2,64,3)
  for z in (self.variable,self.pairs):
   nn.init.zeros_(z[2].weight);nn.init.zeros_(z[2].bias)
 def forward(self,z,prior):
  a,p,_,g=z
  return (prior[0]+self.variable(torch.cat([a,g[:,None].expand_as(a)],-1)).squeeze(-1),
   prior[1]+self.pairs(torch.cat([p,g[:,None,None].expand_as(p)],-1)))
def move(net,adapter,x,y):
 z=net.encode(x,y)
 return adapter(z,net.syntax(z))
def budget(net):return sum(p.numel()for p in net.parameters()if p.requires_grad)
def learning_rate(u,n,base):
 k=max(1,int(.06*n))
 return base*min(1.,(u+1)/k)*(.12+.88*(1+math.cos(math.pi*max(0,u-k)/max(1,n-k)))/2)
def step(optimizer,loss,params):
 optimizer.zero_grad(set_to_none=True);loss.backward()
 v=torch.nn.utils.clip_grad_norm_(params,2,foreach=False)
 optimizer.step()
 return v.detach()
