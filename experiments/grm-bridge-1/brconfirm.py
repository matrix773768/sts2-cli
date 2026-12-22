"""No branch-selection feedback from this point onward."""
from brbase import *
from brplay import produce,result
from brpanel import context,supported
from brpolicy import Player
from brdata import choose_parent
def freeze():
 cfg=lock('protocol');sizes=cfg['sizes'];p=Player('fit')
 assert p.meta['seeds']==SEEDS and len(p.programs)==96
 assert read(X/'qa-fit.json')['maxError']<1e-6 and len(readtab('cold-fit'))==15
 assert all(read(U/f'models/fit/{a}-{s}.json')['epochs']==20 for a in ARMS[1:]for s in SEEDS)
 for k in ['natural','menuIn','growthIn']:
  assert not (U/k).exists()
 assert git('rev-parse','HEAD')==HEAD and snap()==read(X/'baseline.json')
 files0=files('brbase.py brdata.py brmath.py brphysical.py brgrowth.py brlive.py brpolicy.py brfeatures.py brpanel.py brplay.py brconfirm.py')
 tag('confirm',dict(at=now(),identity=p.identity,protocol=fh(X/'protocol.json'),repair=fh(X/'repair.json'),n=sizes['natural'],sizes=sizes,files=files0,arms=ARMS,targets=cfg['acceptance'],statistics=cfg['statistics'],no_outcome_updates=True,roles={k:sig(ids(k))for k in ['menu','growth','natural']},registry=fh(U/'pool.gz'),deploy=[x['id']for x in p.programs],budget='96 BR1 programs/16 draws/5 paired seeds. Scores tied by display order. Freshly loaded for every worker.',
 sampling='all eligible reward menus on a preassigned L tape have equal step probability. First eligible worlds by reservation order. For growth require two later same-act compatible rewards. Never replace unsupported drawn comparisons. Sign of value is minus net loss. Mixed effect uses the preassigned later card and no other intervention.',reviews='M versus X in registry order. Highest M success among deaths measured at first divergence.'))
 print(now(),p.identity)
def one_parent(item):
 k,i,ref=item;r=dict(parent='U',seed=ref[0],path=ref[2],source=ref[3],section=k,old=None,index=i)
 if k=='growth':
  from brgrowth import draw
  return draw(r,i)or dict(r,blocked='fewer than two compatible opportunities')
 return choose_parent(r)
def collect(k,workers,readers):
 from brgrowth import draw
 cfg=lock('confirm');n=cfg['sizes'][k];t=time.monotonic()
 phase=k+'In';assert k in ('menu','growth')and cfg['roles'][k]==sig(ids(k))
 a=ids(k);start=0;selected=[];absent=[];used=[]
 while len(selected)<n and start<len(a):
  m=min(len(a)-start,n-len(selected)if start==0 else max(16,n-len(selected)))
  name=phase+f'-{start:04d}'
  tasks=[[phase,s,'L',None]for s in a[start:start+m]]
  produce(name,tasks,workers=workers,n=48,readers=readers)
  rr=list(result(name));assert len(rr)==m
  pool=U/f'screen/{name}.gz'
  if not pool.exists():
   with ProcessPoolExecutor(3)as pp:
    data=list(pp.map(one_parent,[(k,start+j,ref)for j,(ref,d)in enumerate(rr)],chunksize=4))
   put(pool,data)
  for j,v in enumerate(read(pool)):
   assert v['seed']==a[start+j]
   if len(selected)<n:
    if 'blocked'in v:absent.append(v)
    else:selected.append(v)
   else:used.append(v['seed'])
  start+=m
  update('pool-'+k,len(selected),n,t)
 assert len(selected)==n
 put(U/f'design/{k}.gz',selected)
 if k=='growth':
  put(U/f'design/{k}Growth.gz',selected)
  put(U/f'design/{k}NA.json',dict(skipped=[x['index']for x in absent],requested=n))
 put(U/f'screen/{k}.gz',dict(absent=absent,unused=used,played=start,selected=bind(U/f'design/{k}.gz')))
 print('admitted',k,len(selected),len(absent),len(used))
def choose(k):
 cfg=lock('confirm');p=Player('fit')
 data=read(U/f'design/{k}.gz');assert len(data)==cfg['sizes'][k]
 out=[];t=time.monotonic()
 import bv
 for i,r in enumerate(data):
  v=context(r);path=U/f'picks/{k}/{i:05d}.gz'
  if not path.exists():
   assert not (U/'fights'/k).exists()
   d={a:p.eval(v,a)for a in ARMS[1:]}
   z=dict(id=i,seed=r['seed'],step=r['step'],public=sig(v),query=r['query'],base=r['base'],identity=p.identity,scores=d,picks=dict(L=r['base'],**{k:v['choice'] for k,v in d.items()}),blocked=supported(v))
   put(path,z)
  out.append(bind(path))
  if (i+1)%128==0:update('choose-'+k,i+1,len(data),t)
 put(U/f'picks/{k}.gz',out)
 tag('actions-'+k,dict(time=now(),model=p.identity,roster=bind(U/f'design/{k}.gz'),picks=bind(U/f'picks/{k}.gz')))
def approve(k):
 assert not (U/'fights'/k).exists()
 assert len(unbind(lock('actions-'+k)['picks']))==lock('confirm')['sizes'][k]
if __name__=='__main__':
 with job():
  if sys.argv[1]=='freeze':freeze()
  elif sys.argv[1]=='collect':collect(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
  else:choose(sys.argv[2])
