"""Does richer context help? Preserved train populations vs a held-out P2-L development cohort.
Second-boss log odds. Natural pre-entry association, never causal labels for deployment.
"""
from estimate2 import *
def validation():
 return [v for i in range(28)for v in read(U/f'compare/{i:04d}.gz')]
def sources2(mode):
 tr=training();ev=validation()
 if mode!='local':
  from revisit2 import training0
  p0=[dict(x,group='P0old')for x in training0()]
  tr=p0 if mode=='old'else tr+p0
 assert len(set(r['s']for r in tr+ev))==len(tr)+len(ev)
 return [[(v,r['group'],r['s'])for r in bank for v in r['entries']if v['a']==2]for bank in (tr,ev)]
def arrays(mode):
 tr,ev=sources2(mode)
 fs=[cov(x,g)for x,g,s in tr+ev];sz=len(tr)
 cts=Counter(k for f in fs[:sz]for k in f)
 keys=sorted(k for k,c in cts.items()if c>=12);idx={k:i for i,k in enumerate(keys)}
 x=np.zeros((len(fs),len(keys)),dtype='f')
 for i,f in enumerate(fs):
  for k,v in f.items():
   if k in idx:x[i,idx[k]]=v
 offer=sorted(k for k,c in cts.items()if k.startswith('C:')and c>=160 and k[2:]not in ('AscendersBane','DefendIronclad','StrikeIronclad'))
 mat=x[:,[idx[k]for k in offer]]
 seen=(mat[:sz]>0).astype('f');freq=seen.T@seen
 js=[(int(freq[i,j]),i,j)for i,j in itertools.combinations(range(len(offer)),2)if freq[i,j]>=110]
 js=sorted(js,reverse=True)[:1120]
 means=mat[:sz].mean(0);mat-=means
 pp=np.empty((len(fs),len(js)),dtype='f')
 for q,(n,i,j)in enumerate(js):
  pp[:,q]=mat[:,i]*mat[:,j]
  keys.append('@'+offer[i][2:]+'|'+offer[j][2:])
 x=np.concatenate((x,pp),axis=1)
 y=np.array([v['y']for v,g,s in tr+ev],'d')
 side=dict(names=keys,means={k[2:]:float(m)for k,m in zip(offer,means)},train=sz,support=cts,dev=[s for v,g,s in ev],order=sig([s for v,g,s in tr]),mode=mode)
 return x,y,side
def pfit(Xt,y,lam,torch):
 # Gram acceleration only. Keep double scores and independent convergence check.
 assert Xt.dtype==torch.float32;d=Xt.shape[1]
 beta=np.zeros(d);yt=torch.as_tensor(y,device='cuda');p=torch.full_like(yt,.5)
 for i in range(15):
  w=(p*(1-p)).sqrt().float()
  h=Xt*w[:,None]
  H=h.T@h;del h
  g=(Xt.T@(yt-p).float()).double().cpu().numpy()-lam*beta
  a=H.double().cpu().numpy();del H
  a.flat[::d+1]+=lam;dx=np.linalg.solve(a,g);beta+=dx
  p=torch.sigmoid((Xt@torch.as_tensor(beta,device='cuda',dtype=torch.float32)).double())
  if max(abs(dx))<1.e-5:break
 return beta,i+1
def slope(x,y,side):
 import torch
 torch.use_deterministic_algorithms(True);torch.set_num_threads(1);torch.backends.cuda.matmul.allow_tf32=False
 n=side['train'];keys=side['names'];t=time.monotonic();mode=side['mode']
 assert torch.cuda.mem_get_info()[0]>2.7e9
 a=torch.as_tensor(x,dtype=torch.float32,device='cuda')
 vals={};models={}
 for label,dup,boss,pairscale in [('main',0.,0.,0.),('copy',1.,0.,0.),('target',1.,1.,0.),('pairs',1.,1.,.22),('rich',1.,1.,.60)]:
  if mode=='old'and label!='target':continue
  factors=np.array([dup if k.startswith('D:')else boss if k.startswith('T:')else pairscale if k.startswith('@')else 1. for k in keys],dtype='f')
  idx=np.nonzero(factors)[0];lam=19. if mode=='local'else 30.
  s=a[:n].index_select(1,torch.as_tensor(idx,device='cuda'));s.mul_(torch.as_tensor(factors[idx],device='cuda'))
  b,steps=pfit(s,y[:n],lam,torch);del s
  co=np.zeros(len(keys));co[idx]=b*factors[idx]
  p=1/(1+np.exp(-(x@co)))
  loss=-(y*np.log(p)+(1-y)*np.log1p(-p))
  score=(x[:n].T@(y[:n]-p[:n]))[idx]*factors[idx]-lam*b
  q=float(np.linalg.norm(score,np.inf));assert q<.20,q
  models[label]=dict(weights=co,penalty=lam,steps=steps,grad=q)
  vals[label]=[p[n:],loss[n:]]
  guard();print(mode,label,len(idx),steps,round(q,5),round(loss[n:].mean(),6),round(time.monotonic()-t,2),flush=True)
 return models,vals
def assess(mode):
 x,y,meta=arrays(mode);n=meta['train'];print(mode,x.shape,n,health())
 models,v=slope(x,y,meta)
 put(U/f'glm/{mode}.gz',dict(meta=meta,readout=v,models=models,y=y[n:]))
 rows=[]
 for k,(p,ll)in v.items():
  delta=ll-v.get('main',v['target'])[1]
  avg=delta.mean();err=delta.std(ddof=1)/math.sqrt(len(p))
  rows.append(dict(sample=mode,model=k,train=n,held=len(p),nll=ll.mean(),brier=((p-y[n:])**2).mean(),gain=-avg,low=-avg-1.96*err,high=-avg+1.96*err,steps=models[k]['steps'],grad=models[k]['grad']))
 tab('glm-'+mode,rows)
def coeffs(mode='pool',kind='pairs'):
 z=read(U/f'glm/{mode}.gz');t=z['meta'];w=dict(zip(t['names'],z['models'][kind]['weights']));mu=t['means'];cor=defaultdict(dict)
 for k,v in w.items():
  if k.startswith('@'):
   a,b=k[1:].split('|');cor[a][b]=cor[b][a]=v
 return dict(weights=w,means=mu,pairs=dict(cor),support=t['support'])
if __name__=='__main__':
 with job():assess(sys.argv[1])
