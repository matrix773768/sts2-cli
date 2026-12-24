from spec import *
import poentry,polab,pocold
def test(v):
 gc.disable();i,j=v;a=heritage(i)
 b=poentry.encounter(a,j);reports=[];sample=None;mutations=0
 for key in ['P','W48','A48','A12','A1_32_4']:
  c=config(key,True)
  q=poentry.battle(b,c);z=checkall(q,c,True)
  if key=='P':
   prevp=prev('AF',i,'Safe',j);prior(q,prevp)
   sample=q
  other=poentry.battle(b,dict(c,alternate=True))
  checkall(other,c,True);x=tone(q);y=tone(other)
  assert x==y,pocold.field_diff(x,y)
  for field in ('proof','cost','actor','timing','menu'):
   import copy
   d=copy.deepcopy(q);w=d['world'];g=w['por']['light']['routes'][0]
   if field=='proof':d['proof']['actual']=False
   if field=='cost':g['extra']+=1
   if field=='actor':w['por']['counts'][0]=1
   if field=='timing':w['search_log'][0]['elapsed3']=0
   if field=='menu':w['search_log'][0]['stats']['admitted']+=1
   try:checkall(d,c,True)
   except AssertionError:mutations+=1
   else:raise AssertionError(field)
  reports.append([key,z['roots'],z['actions'],sum(v['rescue'] for v in q['world']['por']['light']['routes']),sig(x)])
  dump(polab.base/f'{i}-{j}-{key}.br',q)
 w=sample['world'];step=w['search_log'][len(w['search_log'])//2]['step']
 for key in ('P','A48'):
  cfg=dict(config(key,True),tx_force=w['tape'][:step],trace=True)
  r=poentry.battle(b,cfg);checkall(r,cfg,True)
  assert r['world']['search_log'][0]['step']==step
  if key=='P':
   x=next(v for v in w['search_log']if v['step']==step)
   for f in ('options','stats','prefixes','actor','scores','chosen','por_decision','has_reference'):
    assert x.get(f)==r['world']['search_log'][0].get(f),(i,j,f)
 return [i,j,reports,mutations,step]
def run(tag,build,workers='4'):
 p=Q/'test'/tag
 ids=[(0,4),(1,12),(20,4),(8,0),(65,13)]
 polab.prepare(p,build,ids)
 with ProcessPoolExecutor(int(workers),initializer=polab.boot,initargs=(p,mp.Value('i',0)))as pool:
  rec=list(pool.map(test,ids))
 assert sum(r[3]for r in rec)==125 and sum(v[3]for r in rec for v in r[2])>0
 put(p/'result.json',rec);print(now(),sum(r[3]for r in rec),[[v[:4]for v in r[2]]for r in rec])
