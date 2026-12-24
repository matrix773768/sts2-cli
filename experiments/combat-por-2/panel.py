"""Locked common PUBLIC root: every fight entrance of donors 0..31. Teacher preference only."""
from pobase import *
import gc
def projected(q,idx):
 w=q['world'];p=w['por'];r=p['light'];t=w['search_log'][0];z=t['stats']
 assert p['public'][0]['step']==0==t['step']and w['audit_root_public']['board']==p['public'][0]['board']
 hit={};quoted={};pure=set()
 for n,x in enumerate(t['options']):
  a=tuple(x['actions']);e=x['end']
  hit[a]=sig(e)
  if 'scores'in t and not e.get('terminal')and t['scores'][n]is not None:quoted[a]=t['scores'][n]
 if r['routes']:
  for j,a in r['routes'][0][3]:
   assert a==t['options'][j]['actions']
   pure.add(tuple(a))
 random={tuple(v['prefix']+[v['reveal_action']]):v for v in t['prefixes']if 'event'in v}
 exact=(z['budget_frontiers']==0 and z['invalid']==0 and z['root_tried']==z['legal'] and z['admitted']==z['legal'])
 d=next((u for u in p['additional']if u['step']==0),None)
 return dict(offers=hit,quoted=quoted,pure=pure,random=random,exact=exact,step=t,first=w['tape'][0],base=t['actor'],
    hp=w['settled'][0]['hp'],donor=q['seed'],act=t.get('co')is not None,
    root=w['audit_root_public'],d=d,uid=idx,support=r['labels'][0]if r['labels']else [])
def compare(worlds,ix,rootid):
 keys=list(worlds);tiers={k:projected(worlds[k],ix)for k in keys}
 base=tiers['Safe'];assert all(v['root']==base['root']for v in tiers.values())
 label='enumerated'if tiers['Safe@384']['exact']else 'known'
 joint={};score={};reveals={};paths=set()
 for v in tiers.values():
  for p,h in v['offers'].items():
   assert joint.setdefault(p,h)==h
   paths.add(h)
  for p,t in v['quoted'].items():
   score[p]=max(t,score.get(p,-math.inf))
  for p,r in v['random'].items():reveals[p]=r['event']
 top=max(score.values(),default=None);out=[];cases=[]
 root=base['root'];menu=root['menu']
 for k,v in tiers.items():
  choices=v['offers'];bids=v['quoted'];f=v['first'];t=v['step'];probe=v['d']
  changes=0;delta=None
  if probe:changes=probe['chosen']!=probe['actions'][0]
  if bids:delta=top-max(bids.values())
  row=dict(id=rootid,arm=k,seed=v['donor'],idx=ix,reference=label,native=t['stats']['steps'],
    unionPaths=len(joint),unionBoards=len(paths),offered=len(choices),projection=len(set(choices.values())),
    shared=len(set(base['offers'])&set(choices)),legal=t['legal'],admitted=t['stats']['admitted'],invalid=t['stats']['invalid'],
    complete=int(v['exact']),first=f,changed=int(f!=base['first']),proposed=v['base'],matched=int(v['base']==base['base']),
    high=int(delta is not None and delta<=.05),comparable=int(top is not None),scoreGap=delta,
    pure=len(v['pure']),pureHigh=int(any(a in bids and bids[a]>=top-.05 for a in v['pure'])),
    supportedLabels=len(v['support']),opportunities=len(v['random']),quote=int(bool(probe)),replacement=int(changes),entry=root['board']['hp'],
    firstCount=t['stats']['root_tried'],gen=t['generation_ns'])
  for name,mask in [('instant',lambda a:len(a)==1),('deep',lambda a:len(a)>1)]:
   a={p for p in base['random']if mask(p)}
   b={p for p in v['random']if mask(p)}
   c={p for p in reveals if mask(p)}
   row.update({name:len(b),name+'W':len(a),name+'Union':len(c),name+'Miss':len(a-b),name+'Added':len(b-a)})
  out.append(row)
 def example(kind,k,detail):
  u=tiers[k]
  cases.append(dict(id=rootid,seed=base['donor'],idx=ix,kind=kind,arm=k,detail=detail,room=worlds[k]['world']['settled'][0]['room'],
    enemy=[e['kind'] for e in root['board']['enemies']],hand=[c['kind'] for c in root['board']['hand']],hp=root['board']['hp'],
    first={n:v['first'] for n,v in tiers.items()},base={n:v['base'] for n,v in tiers.items()},
    post={n:v['hp']for n,v in tiers.items()},legal=menu))
 x=tiers['II']
 extra=[a for a in x['pure']if a in x['quoted'] and a not in tiers['I']['offers'] and a not in base['offers']]
 if extra and base['quoted']and tiers['I']['quoted']:
  best=max(sorted(extra),key=x['quoted'].get);s=x['quoted'][best]
  ref=max(max(base['quoted'].values()),max(tiers['I']['quoted'].values()))
  if s>ref+.05:example('new','II',dict(path=best,C=s,prior=ref))
 for deep in [False,True]:
  diff=sorted(a for a in set(base['random'])-set(x['random'])if (len(a)>1)==deep)
  if diff:example('deep'if deep else 'immediate','II',base['random'][diff[0]])
 for h in ('I','II'):
  l=h+'L'
  if tiers[h]['base']!=tiers[l]['base']:
   example('price',l,dict(H=tiers[h]['base'],L=tiers[l]['base']))
 g=worlds['II']['world']
 if g['settled'][0]['boss']==2 and (not g['settled'][0]['win']or g['por']['light']['route'][16]):
  example('boss','II',dict(route=g['por']['light']['route'],win=g['settled'][0]['win']))
 return out,cases
def work(i):
 p=Q/'runs/AP';z=read(p/'rows'/f'{i}.gz')
 arms={r['arm']:read(resolve(r['artifact'],p))['entries']for r in z}
 assert len({len(c)for c in arms.values()})==1
 items=[];samples=[];dropped=[]
 for j in range(len(arms['Safe'])):
  w={k:g[j]for k,g in arms.items()}
  if not all(a['verified']and a['world']['search_log']for a in w.values()):
   dropped.append([i,j]);continue
  rows,cases=compare(w,j,f'{i}.{j}')
  items+=rows;samples+=cases
 return items,samples,dropped
def run():
 import reader2
 rows=[];cases=[];lost=[]
 with ProcessPoolExecutor(5,initializer=reader2.init)as pool:
  for v,w,d in pool.map(work,range(32)):
   rows+=v;cases+=w;lost+=d
 put(Q/'panel/sample.gz',cases)
 put(Q/'panel/all.gz',rows)
 put(Q/'panel/missing.json',lost)
 print(now(),len(rows),len(lost),Counter(x['kind']for x in cases))
