"""Read-only follow-through on sampled steps and shadow. Runs only after all collection."""
from bind3 import *
def rootgroup(record):
 # Measure this one entry only, not the forced prefix or remainder.
 i=record['i'];out=[]
 for k,r in record['pairs'].items():
  a=get(Q/'runs/roots',i,k)['data'][0]
  w=a['world'];g=w['por']['light']['routes'][0];t=w['search_log'][0];p=w['por']['roots'][0]
  assert r['native']==t['stats']['steps'] and r['latency']==t['elapsed3'] and r['first']==w['tape'][t['step']]
  q=Counter({v:g[v]for v in G})
  q.update({f'rt_{n}':m for n,m in zip(RT,g['rt'])})
  q.update(n=1,open=r['native'],condition=r['cond'],gen=t['generation_ns'],ns=t['elapsed3'],cBorders=sum(not o['end'].get('terminal')for o in t['options']),
     pricedBorders=sum(not o['end'].get('terminal')for o in t['options'])if 'scores'in t else 0,actual=r['nact'],tried=t['stats']['root_tried'],legal=t['legal'],
     initNs=p[1][0],cloneNs=p[1][1],stepNs=p[1][2],freeNs=p[1][3],contestNs=p[1][6],projectNs=g['ns'][0],dfsNs=g['ns'][1],rankNs=g['ns'][2],
     strict=g['rescue']==0,upgrade=g['upgrade']>0,priceable=r['pGap']is not None,present=int(r['pBest']is not None),near=int(r['pGap']is not None and r['pGap']<=.5),
     hit=r['recall'],same=r['sameAction'],lost=r['lost'],gain=r['won'])
  out.append((k,g['class'],q))
 return out
def triggermap(tag):
 z=defaultdict(Counter)
 for i in range(32):
  for j,rooms in read(Q/'shadow'/tag/f'{i}.gz'):
   for k,step,v in rooms:
    for rank,h,index,slot,c,price,actual,win,why,turns,back in v:
     key='return'if back else 'multiple'if turns>=2 else 'one'if turns else 'zeroOrNoTarget'
     for label in (key,'purpose'+str(why),'total'):
      z[label].update(rank=rank+1,submitted=1,accepted=int(slot is not None),C=c,price=price,commit=actual,win=win)
 return [dict(classification=k,**x)for k,x in sorted(z.items())]
def issue():
 case=read(Q/'runs/roots/partial-receipt.json');out=[]
 for k,j,why in case['failed']:
  a=get(Q/'runs/roots',427,k)['data'][j]
  w=a['world'];log=w['search_log'];pos=log[0]['step']
  assert why=='ActionLimit'and pos==34 and not a['verified']
  pubs=w['por']['public'];assert len(pubs)==len(log)
  last=pubs[-1];key=lambda r:sig([r['legal'],r['masked'],r['board']])
  seen=Counter(key(v)for v in pubs);picked=Counter()
  for r in pubs:
   if key(r)==key(last):picked[r['legal'][w['tape'][r['step']]]]+=1
  segment=[]
  for t,r in zip(log[-1000:],pubs[-1000:],strict=True):
   winning=[(i,o['end']['hp'])for i,o in enumerate(t['options'])if o['end'].get('terminal')and o['end']['hp']>0]
   assert r['step']==t['step']and winning
   value=max(x[1]for x in winning);id=t['chosen'];idx=w['tape'][t['step']]
   assert value==71 and r['legal'][idx]=='EndTurn'and t['options'][id]['actions']==[idx]
   assert all(t['scores'][i]==v for i,v in winning)
   assert t['scores'][id]>value and not t['options'][id]['end'].get('terminal')
   segment.append([t['step'],r['board']['hp'],[h['hp']for h in r['board']['enemies']],len(winning),value,t['scores'][id]])
  assert len(segment)==1000
  prices=[t[-1]for t in segment]
  live=last['board'];assert all(s[1:3]==segment[0][1:3]for s in segment)
  out.append(dict(arm=k,last1000=dict(ended=len(segment),winsAvailable=len(segment),start=segment[0],end=segment[-1],
     lo=min(prices),hi=max(prices),mean=fmean(prices),digest=sig(segment),enemy=[h['kind']for h in live['enemies']]),lastTurn=log[-1]['turn'],lastStep=last['step'],n=len(log),open=a['result']['search_steps'],
   distinct=len(seen),lastRepeated=seen[key(last)],picked=picked,lastPublic=key(last),selected=key(pubs[0])))
 return out
def run(tag='flow'):
 start=clock();by=defaultdict(Counter)
 with ProcessPoolExecutor(5)as pool:
  for out in pool.map(rootgroup,matchrows('roots'),chunksize=4):
   for k,j,v in out:
    by[k,'all'].update(v);by[k,str(j)].update(v)
 m=triggermap(tag);x=issue();table(X/'root-cost.csv',[dict(arm=k,group=j,**v)for (k,j),v in sorted(by.items())])
 table(X/'stages.csv',m);put(X/'step-limit.json',x)
 print(now(),clock()-start,[v for v in m if v['classification']=='total'],x[0])
