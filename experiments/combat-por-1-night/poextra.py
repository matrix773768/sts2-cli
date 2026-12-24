"""Extra confirmation of unplanned public roots using disjoint, common conditional samples.
No original Actor logits, teacher labels or privately seeded actual outcomes enter this routine.
"""
from pobase import *
from statistics import fmean
def keys(seed,n,dose,challenge=False):
 from protocol2 import make_keys
 k=make_keys(dict(id=f'{seed}:{n}'),'por-contest-v1'if challenge else 'por-open-v1',dose)
 assert len(set(k))==len(k)==dose
 return k
def shortlist(q,width):
 from protocol2 import signature
 legal=dict(q['ranked']);base=q['baseline']
 assert base in legal
 out=[base]
 def take(test):
  for i,k in legal.items():
   if i in out or not test(i,k)or k['action'].startswith('DiscardPotion'):continue
   if not any(signature(k)==signature(legal[j])for j in out):
    out.append(i);return True
  return False
 imm={t['reveal_action']for t in q['prefixes']if t.get('event')and not t['prefix']}
 take(lambda i,k:k['kind']!='end_turn')
 take(lambda i,k:i in imm and k['kind']!='end_turn')
 take(lambda i,k:k['kind']=='potion')
 take(lambda i,k:k['kind']=='end_turn')
 while len(out)<width and take(lambda i,k:True):pass
 return out[:width]
def contest(q,width):
 from protocol2 import signature
 out=[q['baseline']];legal=dict(q['ranked'])
 reveal={x['reveal_action']for x in q['prefixes']if x.get('event')and not x['prefix'] and x['binding']['kind']in ('potion','card')}
 for i,k in legal.items():
  if i not in reveal or i in out or k['action'].startswith('DiscardPotion')or k['kind']not in ('potion','card'):continue
  if any(signature(k)==signature(legal[j])for j in out):continue
  out.append(i)
 return out[:width]
def pick(menu,quotes,tol):
 if quotes[0]is None:return menu[0]
 best=max([i for i,v in enumerate(quotes)if v is not None],key=lambda j:quotes[j])
 return menu[best] if quotes[best]-quotes[0]>tol else menu[0]
class Quotes:
 def __init__(self,lab,job,cfg):
  self.lab=lab;self.seed=job['seed'];self.offset=len(job.get('prefix',[]));self.offer=None
  self.records=[];self.cfg=cfg;self.planned=None
 def respond(self,q):
  if 'por_keys'in q:
   assert self.offer is None
   offer=q['por_keys'];d=offer['dose'];room=offer['room']
   challenge='option'in offer
   if challenge:
    assert d==self.cfg['challenge'] and self.planned is not None
    ix=offer['option']
    # In Act 2 hard fights the frozen F head can replace the C argmax downstream.
    # Match the actual nominated index, then certify BOTH indices in the post-episode log.
    assert self.planned[0]==ix or (offer['act']==2 and room in ('Elite','Boss'))
    assert self.planned[1][ix]['actions'][0]==offer['baseline']
    menu=contest(offer,self.cfg.get('contestWidth',4))
   else:
    assert d==self.cfg['dose']
    menu=shortlist(offer,self.cfg.get('width',4))
   if len(menu)<2:return None
   k=keys(self.seed,offer['step']+self.offset,d,challenge)
   self.offer=(offer,menu,k)
   return dict(keys=k,actions=menu)
  assert 'por_eval'in q and self.offer
  offer,menu,k=self.offer;self.offer=None
  room=offer['room'];act=offer['act']
  laneid=('B40' if act==1 else self.lab.W)if room in ('Boss','Elite')else'JB'
  lane=self.lab.nv.LAB.lanes[laneid]
  from live_runtime import normalize
  # Only real C boundaries. One batched call per request. Native terminal settlement is exact.
  ends=[v['chance_endpoint']['board']for a in q['por_eval']for v in a if v['status']=='FirstC']
  t=clock()
  values=lane.score(dict(c_menu=[dict(end=e)for e in ends],deck=q['deck']))[1]if ends else []
  cost=clock()-t
  it=iter(zip(ends,values,strict=True))
  class Response:
   def score(self,query):
    end,u=next(it);assert query['c_menu']==[dict(end=end)]
    return 0,[u]
  batches=[];quotes=[]
  duel='option'in offer
  meta={}
  if duel:
   meta.update(option=offer['option'],preNear=self.planned[0])
   batches.append([]);quotes.append(self.planned[2][offer['option']])
  for i,samples in zip(menu[int(duel):],q['por_eval'],strict=True):
   assert [a['key']for a in samples]==k
   rows=[]
   for sample in samples:
    z=normalize(sample,Response(),q['deck'],i)
    if 'rejected_public_fields'in sample:z['rejected_public_fields']=sample['rejected_public_fields']
    rows.append(z)
   batches.append(rows)
   quotes.append(fmean(r['quote']for r in rows)if not any(r.get('failure')for r in rows)else None)
  assert next(it,None)is None
  tol=self.cfg.get('contestMargin',1)if duel else self.cfg.get('margin',1)
  choice=pick(menu,quotes,tol)
  self.records.append(dict(step=offer['step'],entry=offer['entry'],room=room,act=act,width=len(ends),
          lane=laneid,chosen=choice,keys=k,actions=menu,values=quotes,samples=batches,margin=tol,price_sec=cost,**meta))
  return choice
def attach(lab,job,cfg,args):
 offer=Quotes(lab,job,cfg)
 score,extra,clocks=args
 def more(q):
  if 'por_keys'in q or 'por_eval'in q:return offer.respond(q)
  return extra(q)
 def capture(q):
  best,v=score(q)
  offer.planned=(best,q['c_menu'],v)
  return best,v
 return offer,(capture if cfg.get('challenge')else score,more,clocks)
def certify(live,w,prior):
 from native22 import fight_job,proof_job,make_root
 d=w['por'].get('additional',[]);by={t['step']:t for t in w['search_log']};m={f['entry_step']:f for f in w['settled']}
 checks=[];failed=0
 seed=w['world'];n=len(prior)
 for e in d:
  j=e['step'];l=by[j]
  assert w['tape'][j]==e['chosen']
  duel='option'in e
  if duel:
   option=e['option']
   if 'co'in l:assert l['co']['local'][:2]==[e['preNear'],option]
   else:assert e['preNear']==option
   assert l['has_reference']and l['options'][option]['actions'][0]==e['actions'][0]
   assert not e['samples'][0]and e['values'][0]==l['scores'][option]
   if e['chosen']!=e['actions'][0]:
    assert l['por_replaced']==l['score_only']==option and 'chosen'not in l and l['por_decision']==e['chosen']
   else:assert l['chosen']==option
  else:
   assert l['por_decision']==e['chosen'] and e['actions'][0]==l['actor']
   assert 'chosen'not in l
  assert not any(k in l for k in ['chance_override','first_override'])
  assert e['keys']==keys(seed,j+n,len(e['keys']),duel)
  if e['entry']in m:
   f=m[e['entry']];assert f['room']==e['room']
  else:
   part=next(r for r in w['ov_fights']if r['step']==e['entry'])
   assert w['status']=='Truncated'
   f=dict(part,boss=0 if e['room']!='Boss'else e['act'])
  job=fight_job(seed,prior+w['tape'][:j],f)|dict(act=e['act'])
  root=make_root(job,job['prefix'])
  for i,rows in zip(e['actions'][int(duel):],e['samples'][int(duel):],strict=True):
   assert [r['key']for r in rows]==e['keys']
   for r in rows:
    req=proof_job(root,r)
    if req is not None:
     assert r['actions'][0][1]==i
     checks.append((r,req))
    else:failed+=1
 t=clock()
 if checks:live.nv.LAB.audit.verify(checks)
 seconds=clock()-t
 assert all(r['verified']for r,_ in checks)
 for e in d:
  quotes=[by[e['step']]['scores'][e['option']]]if 'option'in e else []
  quotes.extend(fmean(r['quote']for r in a)if all(r['verified']for r in a)else None for a in e['samples'][len(quotes):])
  assert quotes==e['values'] and pick(e['actions'],quotes,e['margin'])==e['chosen']
 return dict(requests=len(d),submitted=len(checks),passed=len(checks),rejected=failed,seconds=seconds)
