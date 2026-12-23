"""Historic natural P2, standard native menus. All trajectories used for development only."""
from base2 import *
def net(device='cpu'):
 import bv,od_live,torch
 ref=read(R/'configs/rep-battle-official.json')['outside']['card_rewards']
 assert ref['step']==32000 and fh(A/ref['path'])==ref['sha256']
 n=od_live.nv.p.native;torch.set_num_threads(1)
 return n.learning,n.model_from(A/ref['path'],device).eval()
def cn(c):return c['kind']+'+'*c['level']
def compact(p,cards,b,t):
 return dict(t=t,a=p['act'],f=p['floor'],h=p['hp'],m=p['max'],g=p['gold'],pot=len(p['potions']),reg=p['region'],boss=p['boss'],deck=[cn(c)for c in p['deck']],gear=[x[0]for x in p['relics']],card=[cn(c)for c in cards],base=b)
def hist(a):
 w=a['world'];assert a['arm']=='L' and a['verified'] and not a['forced']
 m={q['step']:q for q in a['model_requests'] if q['kind']=='card'}
 z=[]
 for r in w['rows']:
  t=r['step']
  if t not in m or m[t]['reason']!='candidate':continue
  p=r['ov_pre'];cs=r['ov']['candidates'];ops=r['opts']
  assert [c['id']for c in cs]==[0,1,2,3] and len(ops)==4 and r['action']==r['ov']['base']==m[t]['choice']==m[t]['base']
  cards=[c['projection']['deck'][-1]for c in cs[:3]]
  assert all(c==w['cards'][u['deck'][-1]]for c,u in zip(cards,ops))
  z.append(compact(dict(p,boss=ops[-1]['boss']),cards,r['action'],t))
 return dict(s=a['seed'],y=None if a['status']=='ActionLimit'else int(a['status']=='Boss2Clear'),y1=int(bool(w['act2_milestones']['boss1'])),offers=z,reason=Counter(q['reason']for q in m.values()))
def extract(chunk):
 dest=U/f'hist/{chunk[0]:04d}.gz'
 if dest.exists():return len(read(dest))
 le,model=models;data=[]
 for r in chunk[1]:
  assert fh(V/r['path'])==r['source'];a=read(V/r['path']);assert a['seed']==r['seed']
  w=a['world'];z=hist(a)
  fm=le.Family(w['cards'],w['maps'])
  rows={r['step']:r for r in w['rows']}
  st=[(fm,fm.state(o))for x in z['offers']for o in rows[x['t']]['opts']]
  if st:
   fm.finish()
   y=le.probability(model,st,'cpu').reshape(-1,4)
   for x,v in zip(z['offers'],y,strict=True):
    x['prob']=v.tolist()
  data.append(z)
 put(dest,data)
 return len(data)
def init():
 global models
 models=net()
def sources():return old.unbind(old.lock('history')['old'])['pool']
def collect(n,workers=2):
 t=time.monotonic();pool=sources()[:n]
 with ProcessPoolExecutor(workers,initializer=init)as ex:
  c=0
  for j in ex.map(extract,[(i//64,pool[i:i+64])for i in range(0,n,64)]):
   c+=j
   if c%512==0 or c==64 or c==n:update('hist',c,n,t)
def historic(n=11776):
 return list(itertools.chain.from_iterable(read(U/f'hist/{i//64:04d}.gz')for i in range(0,n,64)))
if __name__=='__main__':
 with job():collect(*map(int,sys.argv[1:]))
