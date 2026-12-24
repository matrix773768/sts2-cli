"""A. No combat execution. Per-step public legality, segment bounds and enriched differences."""
from pobase import *
import tgmetrics as m,historical,gc
def run_delta():
 old=[];a,b=historical.targets()
 for i,n,ref in read(Q/'old/Delta/ok.json'):
  r=read(resolve(ref,Q/'old/Delta'))
  pair={k:prev('AF',i,k)['entries']for k in ('I','II')}
  for j in sorted({z['j']for z in r}):
   u,v=[next(z['steps']for z in r if z['arm']==k and z['j']==j)for k in ('I','II')]
   left,right=pair['I'][j],pair['II'][j]
   s=m.delta(left,right,u,v)
   tags=['AP'if [i,j]in a else '', 'Boss'if [i,j]in b else '']
   old.append(dict(i=i,j=j,tags=tags,seed=left['seed'],ref=ref,enc=left['world']['settled'][0]['enc'],**s))
 put(X/'first-divergence.json',old)
 print('targeted',len(old),Counter((k,q['kind'],q['commit']<q['step'])for q in old for k in q['tags']if k))
def one(args):
 tag,i,ref=args
 rows=read(resolve(ref,Q/'old'/tag));parts=prev(tag,i,'Safe')['entries']
 result=[];groups=[];counts=Counter()
 for row in rows:
  x=parts[row['j']];w=x['world'];tape=row['steps'];seed=row['seed']
  assert row['tape']==sig(w['tape']) and seed==x['seed']
  pos={r['step']:r for r in tape}
  log={z['step']:z for z in w['search_log']}
  for j,f in enumerate(w['settled']):
   actual=[pos[u[0]]for u in f['actions']]
   if not actual:continue
   act=w['ov_fights'][j]['entry']['act'];room=f['room'];enc=f['enc'];k=j if tag=='AN'else row['j']
   previous=None;seg=[]
   def flush(steps):
    if not steps:return
    z=Counter()
    for r in steps:
     b=r['b'];l=r['step']
     live=sum(e['hp']>0 for e in b['enemies'])
     if live<2:continue
     cells=[m.action(r,d)for d in range(len(r['menu']))if r['mask']!=d]
     free=[a for a in cells if len(a.get('legal',[]))>1]
     option={a['cardUid']for a in free if a['kind']=='ordinary'}
     broad={a['cardUid']for a in free if a.get('attack')}
     move=m.action(r);hit=move['kind']=='ordinary';attack=move.get('attack',False)
     extra=move.get('target')is not None
     t=log.get(l);known=False
     if t:
      known=any(y['end'].get('terminal')and y['end']['hp']>0 for y in t['options'])
     q=dict(n=1,free=int(bool(free)),ordinary=int(bool(option)),broad=int(bool(broad)),two=int(len(option)>=2),
       multiCard=int(len(broad)>=2),targeted=int(extra),attack=int(attack),hit=int(hit),exception=int(attack and not hit),
       other=int(extra and not attack),trigger=int(attack and move['context']),reveal=int(r['event']in ('mechanism_rng','unknown_draw')),
       abstain=int(known and not attack),declined=int(known and not attack and len(steps)==1),window=int(known),root=int(bool(t)))
     z.update(q)
     if extra:counts[(move.get('card'),move['kind'],attack)]+=1
     key=(act,room,enc,live,min(5,b['energy']),min(8,len(b['hand'])),q['reveal'])
     result.append([key,q])
    if not z:return
    ns=m.series(steps);broad=m.series(steps,True);phase=m.series(steps,False,True)
    groups.append([i,seed,k,steps[0]['step'],act,room,enc,len(steps),z['free'],z['ordinary'],z['two'],z['broad'],ns['ordinary'],ns['changes'],ns['forced'],ns['returns'],broad['ordinary'],broad['changes'],phase['changes'],int(bool(z['window'])and not z['attack']),int(z['hit']>0),int(z['root']>0)])
   for cur in actual:
    if previous and (m.cut(previous)or cur['b']['round']!=previous['b']['round']):flush(seg);seg=[]
    seg.append(cur);previous=cur
   flush(seg)
 buf=defaultdict(Counter)
 for key,d in result:buf[key].update(d)
 return list(buf.items()),groups,counts
def run(tag='full'):
 run_delta()
 if tag=='delta':return
 totals=[];bins=[];cards=[]
 for label in ['AF','AN']:
  work=[(label,j,r)for j,n,r in read(Q/f'old/{label}/ok.json')]
  details=defaultdict(Counter);rows=[];cc=Counter()
  with ProcessPoolExecutor(5)as pool:
   for i,(items,groups,counts)in enumerate(pool.map(one,work)):
    for k,d in items:details[k].update(d)
    cc.update(counts);rows+=groups
    if i%64==0:check();progress('public steps',tag=label,i=i)
  for (name,kind,is_attack),number in cc.most_common():
   cards.append(dict(tag=label,card=name,category=kind,attack=is_attack,n=number))
  d=Counter()
  for key,q in sorted(details.items()):
   d.update(q);bins.append(dict(tag=label,**dict(zip('act room enemy alive energyMax5 handMax8 revealed'.split(),key)),**q))
  assert len(rows)>0
  d.update(dict(segments=len(rows),flex=sum(t[8]>0 for t in rows),ordinaryTwice=sum(t[9]>=2 for t in rows),
   simultaneous=sum(t[10]>0 for t in rows),broadTwice=sum(t[11]>=2 for t in rows),
   played2=sum(t[12]>=2 for t in rows),played1=sum(t[12]>0 for t in rows),split=sum(t[13]>0 for t in rows),
   forced=sum(t[14]for t in rows),multiShift=sum(t[13]>=2 for t in rows),returnOnce=sum(t[13]==2 and t[15]==1 for t in rows),
   wide2=sum(t[16]>=2 for t in rows),wideSplit=sum(t[17]>0 for t in rows),phaseSplit=sum(t[18]>0 for t in rows),
   noAttackWithWin=sum(t[19]for t in rows),traces=len(set((t[1],t[2])for t in rows))))
  put(X/(label+'-segments.gz'),dict(schema='ancestor seed j step act room enc length free narrow two broad hits changes forced returns wideHits wideChanges phaseChanges noAttackWin hadHit hadRoot'.split(),rows=rows))
  print(label,d);totals.append(dict(tag=label,**d))
 table(X/'exposure.csv',totals);table(X/'strata.csv',bins);table(X/'cards.csv',cards)
 put(X/'exposure.json',totals)
