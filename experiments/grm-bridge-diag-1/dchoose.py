"""Conditional CV forward entry by exact rank-one updates to the penalized normal equations."""
from db import *
from dfolds import Engine,columns,base,data,targets,center,perc
from dgroup import matrix
import torch,dfolds,dsafe
dfolds.trscale=dsafe.safe
from dold import load
DEVICE='cuda'
def ten(a):return torch.as_tensor(np.ascontiguousarray(a),dtype=torch.float64,device=DEVICE)
def design():
 a=lock('split');ids=lock('guard_clusters')['order'];k=a['select'];g=a['gselect']
 v=read(U/'guard/network.gz');bank={p['id']:p for p in v['bank']}
 tr=data('fit');views=[tr[i]['view']for i in k];gv=[read(P/f'tasks/fitGrowth/{i:05d}.gz')['summary']['view']for i in g]
 e=Engine(views+gv,'selection-v1');pieces=[];t=time.monotonic()
 for j in range(0,len(ids),128):
  mat=np.stack([columns(bank[z],e)[0]for z in ids[j:j+128]],-1).astype('f')
  pieces.append(mat)
  if j%640==0:update('selection-features',min(j+128,len(ids)),len(ids),t)
 buf=io.BytesIO();np.save(buf,np.concatenate(pieces,-1));put(U/'guard/selectmatrix.gz',buf.getvalue())
 print(len(ids),e.stats()['hits'],health(),time.monotonic()-t)
def make(name):
 # Same ordering and transform for S* and T. For growth the decision time may differ.
 ids=lock('guard_clusters')['order'];a=lock('split');k=a['select'];g=a['gselect'];d=load()
 if name=='S':
  src=data();y=targets(src);views=[r['view']for r in src];part=old.rng('fold','discovery').permutation(len(y))%4
  v=read(U/'guard/network.gz');ix={r['id']:j for j,r in enumerate(v['rows'])}
  z=matrix('network').reshape(len(views),4,3,-1)[...,[ix[t]for t in ids]]
  bm=Engine(views,'discovery-a-discovery')
 else:
  z=np.load(io.BytesIO(gzip.decompress((U/'guard/selectmatrix.gz').read_bytes())))
  tr=data('fit');y=d['y'][k].astype(float);views=[tr[i]['view']for i in k]
  part=rng('select-fold').permutation(len(y))%4;bm=Engine(views,'selection-v1')
  assert len(g)==128
 x=np.stack(list(base(views,bm,part.repeat(4)))).reshape(4,len(y),4,-1)
 ok=np.isfinite(y).all(1)
 yield 'absolute',part[ok].repeat(4),x[:,ok].reshape(4,4*ok.sum(),-1),z[:len(y)][ok,:,0].reshape(4*ok.sum(),-1),y[ok].ravel(),'raw'
 yield 'relative',part[ok].repeat(4),(x[:,ok]-x[:,ok].mean(2,keepdims=True)).reshape(4,4*ok.sum(),-1),z[:len(y)][ok,:,1].reshape(4*ok.sum(),-1),center(y[ok]).ravel(),'center'
 if name!='T':return
 net=d['a'][k,...,0].astype(float);u=net[:,:,:3]-net[:,:,3:]
 good=np.isfinite(u).any(1);w=np.nansum(u,1)/np.isfinite(u).sum(1).clip(1)
 dy=(x[:,:,:3]-x[:,:,3:]);yield 'net',np.broadcast_to(part[:,None],w.shape)[good],dy[:,good],z[:len(y),:3,1][good],w[good],'raw'
 gv=[read(P/f'tasks/fitGrowth/{i:05d}.gz')['summary']['view']for i in g];gg=d['g'][np.array(g)+2048,:,0]
 assert np.all(np.isfinite(gg).sum(1)==1)
 i=np.arange(len(g));take=np.isfinite(gg).argmax(1)
 which={s:f for s,f in zip(d['seeds'][k],part)}
 fold=np.array([which[s]for s in d['seeds'][np.array(g)+2048]])
 xg=np.stack(list(base(gv,Engine(gv,'selection-v1'),fold.repeat(4)))).reshape(4,len(g),4,-1)
 yield 'growth',fold,xg[:,i,take]-xg[:,:,3],z[len(y):][i,take,2],gg[i,take].astype(float),'raw'
class Fold:
 def __init__(self,k,p,x,w,y,op):
  tr=p!=k;self.n=int(tr.sum());self.k=k
  # Reorder once so validation is a contiguous trailing slice.
  order=np.r_[np.flatnonzero(tr),np.flatnonzero(~tr)]
  self.x=ten(x[k][order]);self.y=ten(y[order]);v=ten(w[order])
  nn=self.n;mu=v[:nn].nanmean(0);cnt=v[:nn].isfinite().sum(0).clamp(min=1);v=(v-mu).nan_to_num();sd=torch.sqrt((v[:nn]**2).sum(0)/cnt);v=(v/torch.where(sd>1e-4,sd,1.)).clamp(-6,6)
  if op=='center':
   v=v.view(len(v)//4,4,-1);v=(v-v.mean(1,keepdim=True)).view(len(order),-1)
  self.w=v;self.ids=[];xt=self.x[:nn]
  a=self.x@torch.linalg.solve(xt.T@xt+12*torch.eye(xt.shape[1],device=DEVICE,dtype=xt.dtype),xt.T)
  self.z=self.w-a@self.w[:nn];self.t=self.y-a@self.y[:nn]
 def gain(self):
  n=self.n;wt=self.w[:n];zt=self.z[:n];v=self.z[n:];r=self.t[n:]
  self.den=(wt*zt).sum(0)+18
  assert torch.min(self.den)>17.99
  self.beta=(self.t[:n]@wt)/self.den
  return self.beta*(2*(r@v)-self.beta*(v*v).sum(0))
 def add(self,j):
  wj=self.w[:self.n,j];zj=self.z[:,j].clone()
  coef=(wj@self.z[:self.n])/self.den[j]
  self.z.addr_(zj,coef,alpha=-1);self.t-=zj*self.beta[j];self.ids.append(j)
 def check(self):
  xx=torch.cat([self.x,self.w[:,self.ids]],1);xt=xx[:self.n]
  lam=ten([12]*self.x.shape[1]+[18]*len(self.ids))
  a=xx@torch.linalg.solve(xt.T@xt+torch.diag(lam),xt.T)
  err=(self.y-a@self.y[:self.n]-self.t).abs().max().item()
  assert err<1e-6,err
  return err
def dynamic(name):
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.backends.cuda.matmul.allow_tf32=False
 ids=lock('guard_clusters')['order'];n=len(ids);chosen=[];rows=[];curves=[];terms={};t0=time.monotonic();stop=0
 for k,p,x,w,y,op in make(name):
  assert len(p)==len(y)==len(w)==x.shape[1] and np.isfinite(y).all()
  fs=[Fold(j,p,x,w,y,op)for j in range(4)];terms[k]=(fs,len(y),np.var(y))
  del x,w
  print(name,k,len(y),torch.cuda.max_memory_allocated())
 cand=np.ones(n,bool)
 for step in range(96):
  ix=np.flatnonzero(cand);g={};r={};all0=[]
  for k,(fs,size,var)in terms.items():
   a=sum(f.gain()for f in fs).cpu().numpy()[ix]/size;assert np.isfinite(a).all()
   g[k]=a;r[k]=perc(a);all0.append(a/var)
  score0=(r['absolute']+r['relative'])/2
  if name=='T':score0=(score0+r['net']+r['growth'])/3
  pick=int(score0.argmax());b=int(ix[pick]);cand[b]=False;chosen.append(ids[b])
  ratio=np.stack(all0)[:,pick]
  rawscore=(ratio[0]+ratio[1])/2
  if name=='T':rawscore=(rawscore+ratio[2]+ratio[3])/3
  if rawscore<=0 and not stop:stop=step+1
  rows.append(dict(method=name,step=step+1,id=ids[b],conditional=score0[pick],standard=rawscore,forced=int(bool(stop)),**{k:v[pick]for k,v in g.items()},**{k+'Best':ids[ix[v.argmax()]]for k,v in g.items()},**{k+'Max':max(v)for k,v in g.items()}))
  curves.append(np.stack([*g.values(),score0]).astype('f'))
  for k,(fs,size,var)in terms.items():
   for f in fs:
    f.add(b)
    if step in (0,7,47,95):rows[-1][k+'Check']=max(rows[-1].get(k+'Check',0.),f.check())
  if (step+1)%16==0:update('dynamic-'+name,step+1,96,t0)
 for k in terms:
  for z in rows:z[k+'InFinal']=int(z[k+'Best']in chosen)
 tab('path-safe-'+name,rows)
 buf=io.BytesIO();np.savez_compressed(buf,**{str(i):val for i,val in enumerate(curves)})
 p=U/f'guard/{name}.npz';put(p,buf.getvalue())
 tag('safe-'+name,dict(order=chosen,firstForced=stop,seconds=time.monotonic()-t0,peak=torch.cuda.max_memory_allocated(),matrix=bind(p),n={k:x[1]for k,x in terms.items()}))
 print(name,stop,len(ids),torch.cuda.max_memory_allocated(),time.monotonic()-t0)
def freeze():
 d=read(U/'guard/static.gz');d['R']=lock('guard_clusters')['order']
 for k in ['S','Sstar','T']:d[k]=lock('safe-'+k)['order']
 for method in ['naiveF','plainnaiveF']:d.pop(method)
 for j in range(5):d['Q'+str(j)]=list(map(str,rng('Q',j).permutation(d['F'])))
 pools={}
 for mode in ['network','plain']:
  for p in read(U/f'guard/{mode}.gz')['bank']:pools.setdefault(p['id'],p)
 programs={k:[pools[s]for s in v[:96]]for k,v in d.items()}
 assert all(len(a)==96 for a in programs.values())
 assert programs['O']==read(P/'library/fit.gz')['network']
 p=U/'auto.gz';put(p,programs)
 tag('auto',dict(at=now(),protocol=fh(X/'protocol.json'),files=files('dchoose.py dgroup.py dfolds.py dsafe.py numeric.json dridge.py'),programs=bind(p),order={k:v[:96]for k,v in d.items()},weights=lock('lambda')['lam']))
 print('frozen',now(),len(programs),fh(p))
if __name__=='__main__':
 with job():
  mode=sys.argv[1]
  if mode=='matrix':design()
  elif mode=='freeze':freeze()
  else:dynamic(mode)
