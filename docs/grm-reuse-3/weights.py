"""Trusted local state. Weights, optimiser, RNG and cursor are always bound to a digest."""
from analyzer import *
def ckpt(kind,tag,j,arm,stage):return D/kind/tag/str(j)/arm/(str(stage)+'.pt')
def randomstate():
 return dict(cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),py=random.getstate(),np=np.random.get_state())
def setstate(s):
 torch.set_rng_state(s['cpu']);torch.cuda.set_rng_state(s['cuda']);random.setstate(s['py']);np.random.set_state(s['np'])
def keep(p,obj):
 assert not ARC and not (X/'SEAL.json').exists()
 assert not block(p)
 b=io.BytesIO();torch.save(obj,b)
 token=put(p,b.getvalue())
 put(str(p)+'.ok',dict(hash=token,version=torch.__version__,step=obj.get('step')))
 return token
def read(p):
 assert block(p)
 return torch.load(p,map_location='cpu',weights_only=False)
def equal(a,b):
 if torch.is_tensor(a):return torch.is_tensor(b)and torch.equal(a.cpu(),b.cpu())
 if isinstance(a,np.ndarray):return np.array_equal(a,b)
 if isinstance(a,dict):return a.keys()==b.keys()and all(equal(a[k],b[k])for k in a)
 if isinstance(a,(list,tuple)):return len(a)==len(b)and all(equal(q,w)for q,w in zip(a,b))
 return a==b
def gpu():
 return dict(at=now(),device=torch.cuda.get_device_name(),torch=str(torch.__version__),max_allocated=torch.cuda.max_memory_allocated(),
   max_reserved=torch.cuda.max_memory_reserved(),free=torch.cuda.mem_get_info()[0])
def reset(j):
 setup(SEEDS[j]);net=Analyzer().to(DEV)
 return net
def encoder(tag,j,arm,stage=8):
 model=reset(j)
 if arm!='D':
  d=read(ckpt('pre',tag,j,arm,stage));model.load_state_dict(d['net'])
  assert digest(model)==d['model_hash']
 return model
def adapter(j):
 torch.manual_seed(SEEDS[j]+397);return Adapter().to(DEV)
def load_transfer(tag,j,arm,dose):
 net=encoder(tag,j,arm)
 head=adapter(j)
 if dose:
  d=read(ckpt('adapt',tag,j,arm,dose))
  if arm=='D':net.load_state_dict(d['net'])
  head.load_state_dict(d['adapter'])
  assert digest(net)==d['model_hash']and digest(head)==d['head_hash']
 return net.eval(),head.eval()
