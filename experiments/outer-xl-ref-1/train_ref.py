"""Direct original Value. FP32 AdamW. Same Python RNG state and orders in R1/R2."""
from refbase import *
import bank_ref as bk,network,features,torch,gc
import torch.nn.functional as F
env()
torch.set_num_threads(1)
torch.backends.cuda.matmul.allow_tf32=False
torch.backends.cudnn.allow_tf32=False
torch.use_deterministic_algorithms(True)
def cpuweight(m):
 return sha(b''.join(v.detach().contiguous().cpu().numpy().tobytes()for v in m.state_dict().values()))
def savept(p,x):
 b=io.BytesIO();torch.save(x,b);put(p,b.getvalue());return ref(p)
def make(seed):
 torch.manual_seed(seed)
 m=network.Value().cuda()
 assert sum(p.numel()for p in m.parameters())==120457 and network.D==24
 if seed==1117:assert cpuweight(m)==read(E/'m1-rep-11c/model-index.json')['common_initial']
 opt=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=.001,capturable=True,foreach=True)
 return m,opt
def gpu(a):return torch.from_numpy(np.ascontiguousarray(a)).cuda()
def batch(a,i):
 ids=a['ids'][i].long();mid=a['gid'][i].long();p=a['maps'][mid]
 adj=((a['adj'][mid][...,None].int()>>torch.arange(7,dtype=torch.int,device='cuda'))&1).float()
 adj=adj/adj.sum(-1,keepdims=True).clamp_min(1)
 return [a['tags'][ids].int(),a['numbers'][ids],a['kind'][ids].int(),p,adj,*[a[k][i]for k in ('res','boss','moves','phase')]]
def prepare(fn):
 s=torch.cuda.Stream();s.wait_stream(torch.cuda.current_stream())
 with torch.cuda.stream(s):
  for _ in range(3):fn()
 torch.cuda.current_stream().wait_stream(s)
 return s
def capture(fn,s):
 g=torch.cuda.CUDAGraph()
 with torch.cuda.graph(g,stream=s):x=fn()
 return g,x
class Fit:
 def __init__(self,a,m,opt,target):
  self.i=torch.arange(96,device='cuda')
  def calc():
   opt.zero_grad(set_to_none=True)
   loss=F.binary_cross_entropy_with_logits(m(*batch(a,self.i)),target[self.i])
   loss.backward();gn=torch.nn.utils.clip_grad_norm_(m.parameters(),2.,foreach=True)
   return torch.stack((loss.detach(),gn))
  stream=prepare(calc)
  if not opt.state:
   opt.param_groups[0]['lr']=0.;opt.step()
   for s in opt.state.values():
    for v in s.values():v.zero_()
   opt.param_groups[0]['lr']=.001
  def step():
   x=calc();opt.step();return x
  self.g,self.ret=capture(step,stream)
 def run(self,seq):
  buf=torch.empty((len(seq),2),device='cuda')
  for v,b in zip(gpu(seq).unbind(),buf.unbind()):
   self.i.copy_(v);self.g.replay();b.copy_(self.ret)
  x=buf.cpu().numpy()
  if not np.isfinite(x).all():raise ArithmeticError('nonfinite')
  return x
class Eval:
 def __init__(self,a,m):
  self.i=torch.arange(192,device='cuda')
  with torch.no_grad():
   def predict():return m(*batch(a,self.i)).sigmoid()
   self.g,self.ret=capture(predict,prepare(predict))
 def run(self,n):
  out=torch.empty((math.ceil(n/192)*192,),device='cuda')
  for k,x in enumerate(torch.arange(n,device='cuda').split(192)):
   self.i[:len(x)].copy_(x);self.g.replay();out[192*k:192*(k+1)].copy_(self.ret)
  return out[:n].cpu().numpy().astype(float)
def draw(rows,n,arm,rng,steps):
 out=[]
 for _ in range(steps*96):
  pos,size,k,h=rows[rng.randrange(n)]
  if k and rng.randrange(2):x=pos+size+rng.randrange(k)
  elif arm=='R3':x=pos+size+k+rng.randrange(h)
  else:x=pos+rng.randrange(size)
  out.append(x)
 return np.array(out,np.int64).reshape(-1,96)
def fromfiles(refs):
 blocks=[load(r)for r in refs];buckets=[];start=0
 shapes={k:[sum(v['shape'][k][0]for v in blocks),*s[1:]]for k,s in blocks[0]['shape'].items()}
 data=None;offsets=Counter();labs=[]
 for v in blocks:
  a=bk.decode(v['data'])
  if data is None:data={k:torch.empty(shapes[k],dtype=torch.from_numpy(x).dtype,device='cuda')for k,x in a.items()}
  a['ids']+=offsets['tags'];a['gid']+=offsets['maps']
  for item in v['rows']:
   assert item['start']+offsets['ids']==start
   sizes=[len(item[k])for k in ('natural','chosen','node')]
   buckets.append([start,*sizes]);start+=sum(sizes)
   labs.extend([(item['first'],item['both'])]*sum(sizes))
  for k,x in a.items():
   i=offsets[k];data[k][i:i+len(x)].copy_(torch.from_numpy(x));offsets[k]+=len(x)
 assert start==offsets['ids']==len(labs)
 return data,buckets,gpu(np.asarray(labs,np.float32).T.copy())
def devpack():
 path=Z/'bank/dev.json'
 if not path.exists():
  p=bk.Pack();src=read(Z/'baseline/natural.gz');labels=read(Z/'baseline/natural-truth.gz')
  info=[];by=defaultdict(list)
  for r,(yy,ms)in zip(src,labels):
   if 'raw'in r:by[r['id'][0]].append((r,yy))
  s=bk.snap('development');order=read(Y/'partitions.json')['curve']
  for i,v in by.items():
   rec=s.one(order[i]);a=bk.xlbase.source(rec);w=a['world'];rr={r['step']:r for r in w['rows']};states=[]
   for r,yy in v:
    _,t,k,wt,*_=r['id'];row=rr[t//4]
    state=row['opts'][row['action']]if k else row['pre']
    assert r['state']==sig(state)and r['root']==alias(rec['seed'])
    info.append([r['root'],wt/sum(z['id'][3]for z,_ in v),yy[0],yy[2]])
    states.append(state)
   p.add(w,states)
  dat=path.with_suffix('.npz1');put(dat,bk.encode(p.arrays()))
  put(path,dict(rows=info,data=ref(dat),source=fh(Z/'baseline/natural.gz')))
 d=read(path);t={k:gpu(x)for k,x in bk.decode(d['data']).items()}
 q=np.array([v[1:]for v in d['rows']])
 assert abs(q[:,0].sum()-len(set(z[0]for z in d['rows'])))<1e-6
 return t,q
def devloss(q,prob,col):
 p=np.clip(prob,1e-7,1-1e-7);loss=np.where(q[:,col],-np.log(p),-np.log1p(-p))
 return float(np.average(loss,weights=q[:,0]))
def loadpt(r):return torch.load(verify(r),weights_only=False,map_location='cpu')
def restore_state(m,opt,state):
 m.load_state_dict(state['model']);opt.load_state_dict(state['optimizer'])
 torch.set_rng_state(state['torch']);torch.cuda.set_rng_state(state['cuda'])
def snapshot(m,opt,rng,pos):
 return dict(model=m.state_dict(),optimizer=opt.state_dict(),torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),rng=rng.getstate(),step=pos)
def pilot():
 # On a tiny immutable slice, compare every bit of the computational inputs.
 paths=[ref(Z/'bank/train/00000.json')]
 a,b,y=fromfiles(paths)
 seed0=1117;m,opt=make(seed0);prior=cpuweight(m)
 seq=draw(b,len(b),'R1',random.Random(seed0),6)
 t=gpu(seq[0]);ref0=bk.expand(bk.decode(load(paths[0])['data']),seq[0])
 for u,v in zip(batch(a,t),ref0):np.testing.assert_array_equal(u.cpu().numpy(),v)
 with torch.no_grad():before=m(*batch(a,t)).detach().cpu()
 fit=Fit(a,m,opt,y[0]);assert cpuweight(m)==prior
 q=fit.run(seq[:3]);state=snapshot(m,opt,random.Random(1),3);bio=io.BytesIO();torch.save(state,bio)
 q2=fit.run(seq[3:]);final=cpuweight(m)
 mm,op=make(seed0);restore_state(mm,op,torch.load(io.BytesIO(bio.getvalue()),map_location='cpu',weights_only=False))
 fit2=Fit(a,mm,op,y[0]);np.testing.assert_array_equal(q2,fit2.run(seq[3:]));assert final==cpuweight(mm)
 me,oe=make(seed0)
 for j,s in enumerate(gpu(seq)):
  oe.zero_grad(set_to_none=True);l=F.binary_cross_entropy_with_logits(me(*batch(a,s)),y[0,s]);l.backward();torch.nn.utils.clip_grad_norm_(me.parameters(),2.,foreach=True);oe.step()
  assert abs(float(l.detach())-np.concatenate([q,q2])[j,0])<1e-6
 assert final==cpuweight(me)
 print('exact',prior,final,q[-1])
 put(Z/'bank/pilot.json',dict(seed=seed0,initial=prior,logits=sha(before.numpy().tobytes()),restored_and_eager=final,steps=6,loss=np.concatenate([q,q2]),sampler=sha(seq.tobytes())))
def train(arm,n,seed,last,matched,a,rows,labels,dev,q,config):
 d=Z/f'fits/{n}/{arm}-{seed}'
 result=d/'complete.json';cursor=d/'cursor.json'
 if result.exists():
  assert read(result)['config']==config
  return ref(result)
 t=time.perf_counter();m,opt=make(seed);rng=random.Random(seed);begin=cpuweight(m)
 col=2 if arm=='R2'else 1;out=[];pos=0
 if cursor.exists():
  r=read(cursor);assert r['config']==config
  out=r['records'];state=loadpt(out[-1]['file'])
  restore_state(m,opt,state);rng.setstate(state['rng']);pos=state['step']
  assert pos==out[-1]['step'];del state
 fit=Fit(a,m,opt,labels[col-1]);ev=Eval(dev,m)
 for step in sorted(set(range(256,last+1,256))|{matched}):
  if step<=pos:continue
  health0=safe();begin_t=time.time();seq=draw(rows,n,arm,rng,step-pos)
  loss=fit.run(seq);p=ev.run(len(q));assert np.isfinite(p).all()
  assert all(v['step'].item()==step for v in opt.state.values())
  path=d/f'{step}.pt'
  if path.exists():
   r=loadpt(ref(path));assert r['step']==step and r['rng']==rng.getstate()
   assert all(torch.equal(r['model'][k],v.cpu())for k,v in m.state_dict().items())
   assert sig([r['optimizer']['param_groups']])==sig([opt.state_dict()['param_groups']])
   for k,v in opt.state_dict()['state'].items():
    assert all(torch.equal(r['optimizer']['state'][k][j],x.cpu())for j,x in v.items())
  else:savept(path,snapshot(m,opt,rng,step))
  a1=devloss(q,p,1);a2=devloss(q,p,2)
  out.append(dict(step=step,start=pos,train=float(loss[:,0].mean()),clip_rate=float((loss[:,1]>2).mean()),peak_norm=float(loss[:,1].max()),dev=(a1 if col==1 else a2),
   dev_first=a1,dev_both=a2,weights=cpuweight(m),order=sha(seq.tobytes()),file=ref(path),dev_hash=sha(p.tobytes()),wall=time.time()-begin_t,health=health0))
  put(cursor,dict(config=config,records=out),replace=True)
  pos=step
 best=min((r for r in out if r['step']%256==0),key=lambda r:(r['dev'],r['step']))
 assert pos==last
 meta=dict(arm=arm,n=n,seed=seed,first=begin,dev_min=best['step'],matched=matched,last=last,records=out,config=config,seconds=time.perf_counter()-t,peak=torch.cuda.max_memory_allocated())
 put(result,meta);print('done',arm,n,seed,best['step'],round(out[-1]['dev'],6),round(meta['seconds'],1),now())
 return ref(result)
def fitall():
 assert (Z/'bank/pilot.json').exists()
 design=read(Z/'identity.json')
 a,rows,labels=fromfiles(read(Z/'bank/training.json')['refs'])
 dev,q=devpack();print('cuda',len(rows),len(q),torch.cuda.memory_allocated(),now())
 config=dict(design=fh(Z/'identity.json'),training=fh(Z/'bank/training.json'),dev=fh(Z/'bank/dev.json'),pilot=fh(Z/'bank/pilot.json'),network=fh(R/'engine/ActOne/network.py'),
  code=fh(Path(__file__)),bank=fh(HERE/'bank_ref.py'),torch=str(torch.__version__),device=torch.cuda.get_device_name(),extra='R3 first act XL nodes, actual chosen unchanged')
 put(Z/'plan.json',config)
 out=[]
 for n in [8192,16384,32768]:
  for arm in (['R1']if n<32768 else ['R1','R2','R3']):
   for seed0 in design['seeds']:
    out.append(train(arm,n,seed0,*design['doses'][str(n)],a,rows,labels,dev,q,sig(config)))
    gc.collect()
 put(Z/'trained.json',dict(jobs=out,config=sig(config)))
if __name__=='__main__':
 if sys.argv[-1]=='pilot':
  with lock('pilot'):
   check();pilot()
 else:
  with job('fit'):fitall()
