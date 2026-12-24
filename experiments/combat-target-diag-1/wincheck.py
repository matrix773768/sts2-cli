"""Descriptive follow-up on closed evidence. Separates not committing a known win from actual delay."""
from pobase import *
import tgmetrics as m
def collect(d):
 folder=Q/'trials/confirm'
 ans={}
 for i,j,k,s,status,ref in read(d):
  z=read(resolve(ref,folder))
  w=z['record']['world'];t=w['tg'];f=w['settled'][0]
  a=ans.setdefault(k,Counter());a['battles']+=1
  for h in w['search_log']:
   wins=[o['actions']for o in h['options']if o['end'].get('terminal')and o['end']['hp']>0]
   if not wins:continue
   a['known']+=1
   j0=h['step'];r=t[j0]
   plan=m.decision(w,h)['commit']
   if plan in wins:continue
   a['notExact']+=1
   if any(n[:len(plan)]==plan for n in wins):a['prefix']+=1
   if w['tape'][j0:]in wins:a['eventualExact']+=1
   if not f['win']:a['loss']+=1
   elif t[-1]['b']['round']==r['b']['round']:a['sameRound']+=1
   else:a['laterWin']+=1
  for u,r in enumerate(t):
   if r['post']['n']['used']==r['prior']['n']['used']:continue
   a['switch']+=1
   v=m.action(r);uid=int(v['target'])
   hit=any(y[0]==5 and y[1]==uid for y in r['effects'])
   if hit:a['downOnSwitch']+=1
   if hit and r['event'] in ('deterministic','terminal'):a['downNoRevelation']+=1
   if hit:
    if u and t[u-1]['event']=='deterministic'and t[u-1]['b']['round']==r['b']['round']:
     before=t[u-1]
     if any(m.action(before,j).get('cardUid')==v['cardUid'] and m.action(before,j).get('target')==v['target'] for j in range(len(before['menu']))if j!=before['mask']):a['earlierLegal']+=1
 return ans
def run():
 assert read(X/'closed.json')==read(Q/'closed.json')
 assert healthy(health())
 totals={k:Counter()for k in ('P','F','F1')}
 paths=sorted((Q/'trials/confirm/index').glob('*.gz'))
 assert len(paths)==1024
 with ThreadPoolExecutor(3) as pool:
  for d in pool.map(collect,paths):
   for k,v in d.items():totals[k].update(v)
 proof=read(Q/'read/confirm.gz')
 for k,x in totals.items():
  for out,orig in [('known','couldWin'),('notExact','delayWin'),('switch','shift')]:assert x[out]==sum(y.get(orig,0)for y in proof if y['arm']==k)
  assert x['battles']==4878 and x['sameRound']+x['laterWin']+x['loss']==x['notExact']
 if ARC:assert read(X/'wincheck.json')==totals
 else:put(X/'wincheck.json',totals)
 print(totals)
if __name__=='__main__':run()
