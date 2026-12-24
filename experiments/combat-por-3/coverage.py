"""OFFLINE ONLY. No imports from the worker. Align by ancestral input, never by outcome."""
from spec import *
import work
def extract(q):
 w=q['world'];p=w['por'];t=w['search_log'][0];u=t['step'];s=t['stats']
 # Exact observable commits and executable one-step fallbacks.
 ends={};score={};wins={};options=t['options'];chosen=tuple(commit(t,w))
 for j,v in enumerate(options):
  h=v['end'];a=tuple(v['actions']);ends[a]=sig(h)
  if h.get('terminal'):
   if h['hp']>0:wins[a]=h['hp']
  elif 'scores'in t:score[a]=t['scores'][j]
 requests={tuple(r['prefix']+[r['reveal_action']]):r['event']for r in t['prefixes']if 'event'in r}
 one={k:v for k,v in requests.items()if len(k)==1};deep={k:v for k,v in requests.items()if len(k)>1}
 extra=next((y for y in p['additional']if y['step']==u),{})
 c=[y for y in q['result']['c_receipts']if y['step']==u]
 bids={tuple([a])for a in extra.get('actions',[]) if a in [x[0]for x in one]}
 bids.update((v['path'][0],)for y in c for v in y['candidates'])
 paths=set(ends)|bids|{chosen}
 if not t['has_reference']:paths.add((t['actor'],))
 g=p['light']['routes'][0]if 'elapsed3'in t else {}
 first={v[0]for v in paths}
 physical=sum(v['physical']for a in [q['result'][k+'_receipts']for k in 'bc'] for r in a if r['step']==u for v in r['samples'])
 physical+=sum(v['physical']for batch in extra.get('samples',[])for v in batch)
 ent=w['audit_root_public']
 bd=p['public'][0]['board'] if p['public']else ent['board']
 return dict(sig=position(t,w) if u else sig(ent),t=t,ends=ends,paths=paths,choice=chosen,one=one,deep=deep,
   wins=wins,score=score,open=s['steps'],g=g,cond=physical,chosen=chosen[0],first=first,d=extra,
   done=s['budget_frontiers']==0 and s['root_tried']==s['legal'],hp=w['settled'][0]['hp'],enemies=sum(x['hp']>0 for x in bd['enemies']))
def union(r):
 c={};u={};gap=0.
 for a in r:
  for k,v in a['ends'].items():assert u.setdefault(k,v)==v
  for k,v in a['score'].items():
   gap=max(gap,abs(c.get(k,v)-v));c[k]=max(c.get(k,v),v)
 return max(c.values(),default=None),len(c),len(u),gap
def paired(p,z):
 assert p['sig']==z['sig']
 t=z['t'];s=t['stats'];g=z['g'];u=p['choice'];a=z['choice'];w=p['wins'];d=z['d']
 row=dict(legal=t['legal'],enemies=z['enemies'],native=z['open'],cond=z['cond'],latency=t.get('elapsed3'),generation=t['generation_ns'],
   classId=g.get('class'),rescue=g.get('rescue'),upgrade=g.get('upgrade'),why=g.get('reason'),light=g.get('light'),
   first=a[0],nact=len(a),offered=len(z['ends']),c=len(z['score']),priced=len(t.get('scores',[])),hard=int('co'in t),ref=int(t['has_reference']),
   nP=len(u),pOpen=p['open'],pFirst=u[0],pWin=int(bool(w)),winPath=int(bool(z['wins'])),pChooseWin=int(u in w),chooseWin=int(a in z['wins']),
   recall=int(u in z['paths']),headRecall=int(u[0]in z['first']),sameAction=int(a[0]==u[0]),sameCommit=int(a==u),Pexact=int(u in p['ends']),
   lost=int(bool(w)and not z['wins']),won=int(bool(z['wins'])and not w),lostChosenWin=int(u in w and u not in z['ends']),
   Pdirect=len(p['one']),Pdeep=len(p['deep']),direct=len(z['one']),deep=len(z['deep']),reveal=int(a in z['one']),
   directHit=len(p['one'].keys()&z['one'].keys()),deepHit=len(p['deep'].keys()&z['deep'].keys()),known=s['known_draws'],
   afterPrice=int(bool(d)and d['chosen']!=d['actions'][0]),contest=int('option'in d),public=p['sig'])
 top,count,states,drift=union([p,z]);r=max(z['score'].values(),default=None);b=max(p['score'].values(),default=None)
 row.update(best=r,pBest=b,pGap=None if b is None or r is None else b-r,drift=drift)
 return row
def compare(i):
 gc.disable();allq={};result=[]
 for tag in ('pilot','dose','fixed')if i<32 else ('dev',):
  p=Q/'runs'/tag
  for k in read(p/'plan.json')['names']:allq[k]=work.get(p,i,k)['data']
 p0=allq['P'];size=len(p0)
 if i<32:
  for k in ('Safe','Safe@384','I','II','IL','IIL'):
   allq[k]=prev('AP',i,k)['entries']
 assert all(len(v)==size for v in allq.values())
 for j in range(size):
  arms={k:extract(v[j])for k,v in allq.items()if v[j]['verified']}
  if 'P'not in arms:continue
  x=arms['P']
  if i<32:
   ref=arms['Safe']
   assert x['sig']==ref['sig']and x['ends']==ref['ends'] and x['choice']==ref['choice']and x['score']==ref['score']and x['open']==ref['open']
   # Freeze the historic reference. New evidence may exceed its maximum.
   top,ct,n,err=union([arms[k]for k in ('Safe','Safe@384','I','II','IL','IIL')])
   high=arms['Safe@384'];steps=high['open']
   h=max(high['score'].values(),default=None)
  for k,a in arms.items():
   y=dict(i=i,j=j,arm=k,**paired(x,a))
   if i<32:
    m=y['best'];y.update(highTop=top,highC=ct,highPaths=n,highDrift=err,highNative=steps,only384=h,
      unionGap=top-m if top is not None and m is not None else None,b384Gap=h-m if h is not None and m is not None else None)
   result.append(y)
 return result
def run(tag,n,workers='6'):
 check();t=clock();total=0;p=Q/'cover'/tag
 with ProcessPoolExecutor(int(workers))as pool:
  for i,v in enumerate(pool.map(compare,range(int(n)))):
   if not i%16:check();progress('panel',done=i,total=n)
   put(p/f'{i}.gz',v);total+=len(v)
 put(p/'done.json',dict(count=total,n=int(n),seconds=clock()-t,at=now()))
 print(tag,now(),total,clock()-t)
