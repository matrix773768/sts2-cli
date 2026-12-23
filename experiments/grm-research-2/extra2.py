"""Stateless score corrections. No direct access to trajectories or outcomes."""
from base2 import *
def online(cfg,q):
 p=q['public'];b=q['decision']['base']
 k='transition'if q['after']else str(p['act'])
 if k not in cfg['plans']:return b
 plan=cfg['plans'][k]
 if plan.get('expose'):
  from legacy2 import score
  return int(score(q,True).argmax())
 cards=[o['projection']['deck'][-1]for o in q['decision']['candidates'][:3]]
 if plan.get('raw'):
  from legacy2 import score
  y=score(q);z=np.log(np.maximum(y,1.e-7)/np.maximum(1.-y,1.e-7))
  values=(z-z[-1])*plan['raw']
 else:values=np.zeros(4)
 dataset=cfg['coefficients']
 for i,c in enumerate(cards):
  key=c['kind']
  if key not in dataset:
   if i==b:return b
   values[i]=-1e9;continue
  spec=dataset[key]
  found=any(t['kind']==key for t in p['deck'])
  values[i]+=plan.get('take',0)
  for col,scale in plan['weights'].items():
   z=spec[col]
   values[i]+=scale*(z['main']+(z['up']if c['level']else 0)+plan.get('repeat',0)*found*z['dup']+plan.get('enemy',0)*z.get(q['boss'],0))
  if plan.get('pair'):
   values[i]+=sum(spec['pair'].get(t['kind'],0.)for t in p['deck'])*plan['pair']
 ticks=[int(round(float(v)*1e8))for v in values];j=ticks.index(max(ticks))
 return j if ticks[j]-ticks[b]>round(plan['margin']*1e8)else b
def cross(cfg,q):
 # Recompute with a distinct coefficient loop and independently projected ids.
 d=q['decision'];p=q['public'];base=d['base']
 spec=cfg['plans'].get('transition'if q['after']else str(p['act']))
 if not spec:return base
 if spec.get('expose'):
  from legacy2 import score
  vals=score(q,True)
  return max(range(4),key=lambda a:vals[a])
 prob=None
 if spec.get('raw'):
  from legacy2 import score
  prob=score(q)
 nn=Counter(c['kind']for c in p['deck'])
 vals={3:0.}
 for op in d['candidates']:
  ix=op['id']
  if ix==3:continue
  card=op['projection']['deck'][len(p['deck'])];meta=cfg['coefficients'].get(card['kind'])
  if not meta:
   if ix==base:return base
   continue
  terms=[spec.get('take',0)]
  if prob is not None:
   lp=lambda u:math.log(max(1e-7,u))-math.log(max(1e-7,1-u))
   terms.append(spec['raw']*(lp(prob[ix])-lp(prob[-1])))
  for name,r in spec['weights'].items():
   w=meta[name]
   terms.extend([r*w['main'],r*w['up']*int(card['level']>0),r*spec.get('enemy',0)*w.get(q['boss'],0)])
   if nn[card['kind']]:terms.append(r*w['dup']*spec.get('repeat',0))
  if spec.get('pair'):terms.extend(spec['pair']*n*meta['pair'].get(c,0.)for c,n in nn.items())
  vals[ix]=math.fsum(terms)
 ticks={k:round(v*100000000)for k,v in vals.items()}
 best=max(ticks.values())
 if best-ticks[base]<=round(spec['margin']*100000000):return base
 return min(i for i,u in ticks.items()if best==u)
