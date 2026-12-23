"""Independent sample replay, checkpoint accounting, and cold forwards. No menu labels."""
from refbase import *
import network,features,torch,ast
import bank_ref as bk
env()
torch.set_num_threads(1);torch.backends.cuda.matmul.allow_tf32=False
def simple_draw(data,arm,n,seed0):
 rng=random.Random(seed0);pop=range(n)
 # Replay original choice calls against explicit ordered reservoirs.
 starts=[];offset=0
 for r in data[:n]:
  pools=[]
  for k in ['natural','chosen','node']:
   size=len(r[k]);pools.append(range(offset,offset+size));offset+=size
  starts.append(pools)
 def one():
  g,k,h=starts[rng.choice(pop)]
  return rng.choice(k if k and rng.randrange(2)else (h if arm=='R3'else g))
 return rng,one
def digest(m):return sha(b''.join(x.detach().cpu().contiguous().numpy().tobytes()for x in m.values()))
def step_audit(j,rows,config):
 seed0=j['seed'];arm=j['arm'];n=j['n'];curves=j['records']
 checkpoints=read(Z/'identity.json')['doses'][str(n)]
 assert [j['last'],j['matched']]==checkpoints and [r['step']for r in curves]==sorted(set(range(256,j['last']+1,256))|{j['matched']})
 torch.manual_seed(seed0)
 assert j['first']==digest(network.Value().state_dict())and j['config']==config
 rng,one=simple_draw(rows,arm,n,seed0)
 prev=0
 for rec in curves:
  ck=torch.load(verify(rec['file']),map_location='cpu',weights_only=False)
  step=ck['step'];assert step==rec['step']and prev==rec['start']
  assert rec['weights']==digest(ck['model'])and all(torch.isfinite(x).all() for x in ck['model'].values())
  pg=ck['optimizer']['param_groups'][0];assert pg['weight_decay']==pg['lr']==.001
  assert len(ck['optimizer']['state'])==len(ck['model'])and all(v['step']==step for v in ck['optimizer']['state'].values())
  ix=np.fromiter((one()for _ in range(96*(step-prev))),np.int64)
  assert sha(ix.tobytes())==rec['order']and rng.getstate()==ck['rng']
  prev=step
 assert min((r['dev'],r['step'])for r in curves if not r['step']%256)[1]==j['dev_min']
def menu_items():
 rows=read(Z/'baseline/menu.gz');items=[]
 for j,d in enumerate(panel()):
  if d['act']!=1 or rows[j]['after']:continue
  path,h,_=d['refs'][d['base']];assert fh(L/path)==h
  x=read(L/path);w=x['world'];row=next(x for x in w['rows']if x['step']==d['step'])
  assert x['verified']and x['seed']==d['seed'] and rows[j]['state_hash']==sig([row['pre'],row['opts']])
  f=features.Family(w['cards'],w['maps']);states=[(f,f.state(s))for s in row['opts']];f.finish()
  items.append([rows[j]['root'],network.packed(states,'cpu')])
 assert len(items)==388
 return items
def dev_items():
 d=read(Z/'bank/dev.json');a=bk.decode(d['data']);q=np.array([r[1:]for r in d['rows']]);assert q.shape[1]==3
 x=[]
 for i in range(0,len(q),192):
  x.append([torch.from_numpy(v)for v in bk.expand(a,np.arange(i,min(i+192,len(q))))])
 return x,q
def forward(m,items,dev,q):
 with torch.no_grad():
  v=np.stack([m(*x).sigmoid().double().numpy()for _,x in items])
  p=torch.cat([m(*x).sigmoid()for x in dev]).double().numpy().clip(1e-7,1-1e-7)
  assert np.isfinite(v).all()and np.isfinite(p).all()
  losses=[float(np.average(-np.log(np.where(q[:,h],p,1-p)),weights=q[:,0]))for h in (1,2)]
 return v,p,losses
def coverage():
 rows=read(X/'training-roots.gz')
 assert len(rows)==32768
 s=bk.snap('n32768');det=Counter()
 for i,r in enumerate(rows):
  orig=s.one(i)
  assert alias(orig['seed'])==r['root']and r['first']==orig['y'][0]and r['both']==orig['y'][2]and orig['ref'][3]==r['raw_input']
  assert all(t<r['cut']and t%4==0 for t in r['node'])
  assert all(t<r['cut']and t%4==1 for t in r['chosen'])
  assert len(r['natural'])==min(r['raw'],24) and len(r['natural'])==len(set(r['natural']))
  assert all((t//4*4+4 if t%4==2 else t)<r['cut']for t in r['natural'])
  if i%512==0:
   _,w,lists,raw=bk.extract(s,i)
   assert all(r[k]==v for k,v in raw.items())
   assert r['digest']==sig([v for seq in lists for _,v in seq])
   det['raw_checked']+=1
 # Verify XL nodes directly for existing immutable bank, without consulting other training tasks.
 j=0
 for ref0 in read(Y/'banks/n8192/index.json')['batches']:
  for v in load(ref0,Y)['rows']:
   r=rows[j];assert r['root']==alias(v['seed'])
   for key,other in [('nodes','node'),('choices','chosen')]:
    assert r[other]==[x[0]for x in v[key]if x[0]<r['cut']]
   j+=1
 assert j==8192
 out=[]
 for n in [8192,16384,32768]:
  w=rows[:n];out.append(dict(n=n,first=sum(r['first']for r in w),both=sum(r['both']for r in w),ordinary=sum(r['raw']for r in w),
    pool=sum(len(r['natural'])for r in w),chosen=sum(len(r['chosen'])for r in w),empty_chosen=sum(not r['chosen']for r in w),
    nodes=sum(len(r['node'])for r in w),intersection=sum(len(set(r['node'])&set(r['natural']))for r in w),
    empty_Boss=sum(r['empty']for r in w)))
 table(X/'tables/coverage.csv',out)
 return rows,dict(count=det,xl=j,coverage=out)
def run():
 source=read(Z/'trained.json');config=source['config'];assert config==sig(read(Z/'plan.json'))
 rows,stats=coverage();items=menu_items();dev,q=dev_items()
 outs={};curves=[];paths=[];configs={};errors=[]
 seeds=read(Z/'identity.json')['seeds']
 for doc in source['jobs']:
  j=load(doc);step_audit(j,rows,config);arm,n,seed0=j['arm'],j['n'],j['seed']
  tag=f'{arm}.{n}.s{seeds.index(seed0)}';configs[arm,n,seed0]=j
  print('audit',tag,now(),flush=True)
  for u in j['records']:
   curves.append(dict(model=tag,seed=seed0,**{k:v for k,v in u.items()if k not in ('file','health')},free=u['health']['free'],ram=u['health']['ram']))
  for step in sorted(set(j[x]for x in ('last','matched','dev_min'))):
   c=next(x for x in j['records']if x['step']==step);state=torch.load(verify(c['file']),map_location='cpu',weights_only=False)
   m=network.Value().eval();m.load_state_dict(state['model'])
   menus,prob,ce=forward(m,items,dev,q)
   err=max(abs(ce[h]-c[a])for h,a in enumerate(('dev_first','dev_both')))
   assert err<2e-6,(err,ce,c);errors.append(err)
   for key in ('last','matched','dev_min'):
    if j[key]!=step:continue
    key0=f'{tag}.{key}';outs[key0]=dict(step=step,weight=c['file'],menu=menus,dev=prob)
    paths.append(dict(model=key0,seed=seed0,step=step,hash=c['file']['hash'],loss1=ce[0],loss2=ce[1],target='both'if arm=='R2'else'first'))
  safe()
 assert len(configs)==15
 for seed0 in seeds:
  a,b,c=[configs[k,32768,seed0]for k in ('R1','R2','R3')]
  assert a['first']==b['first']==c['first']
  assert [r['order']for r in a['records']]==[r['order']for r in b['records']]
  assert [r['order']for r in a['records']]!=[r['order']for r in c['records']]
 assert len(outs)==45
 table(X/'tables/checkpoints.csv',paths);table(X/'tables/curves.csv',curves)
 put(Z/'B/predictions.gz',dict(inputs=fh(Z/'trained.json'),order=[u[0]for u in items],slots=list(range(4)),models=outs))
 put(Z/'B/frozen.json',dict(scores=ref(Z/'B/predictions.gz'),code=fh(Path(__file__)),stats=stats,n_ckpt=len(curves),
   cold=len(errors),max_BCE_error=max(errors),draws=sum(r['last']for r in configs.values())*96,job_count=len(configs)))
 print('sealed',read(Z/'B/frozen.json'),now())
if __name__=='__main__':
 with job('cold and audit'):run()
