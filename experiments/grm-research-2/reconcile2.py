"""Read-only identity checks for the frozen endpoint, predefined cuts and costs. Standard library, optional NumPy."""
from recount2 import *
def decode(v):
 if v=='?':return None
 assert v in ('0','1')
 return int(v)
def verify_rows(rows,moves):
 names=('reach1','clear1','reach2','clear2')
 out=Counter();split=Counter();hits=set()
 for i,r in enumerate(rows):
  key=r['seed']
  assert key not in hits
  hits.add(key)
  for arm in 'LC':
   st=r['status'+arm]
   assert st in ('Death','Boss2Clear','NativeFailure','ActionLimit')
   vector=[decode(r[n+arm]) for n in names]
   if st=='NativeFailure':assert vector==[None]*4
   if st=='ActionLimit':assert vector[-1] is None
   if st in ('Death','Boss2Clear'):assert None not in vector and vector[-1]==int(st=='Boss2Clear')
   assert all(x==1 or y!=1 for x,y in zip(vector,vector[1:]))
   assert all(x is not None or y is None for x,y in zip(vector,vector[1:]))
  link=r['hashL']==r['hashC'];m=int(r['changed'])
  assert link==(i%16!=0 and not m and 'NativeFailure' not in (r['statusL'],r['statusC']))
  out['shares']+=int(link)
  if not m:
   assert key not in moves and all(r[q+'L']==r[q+'C']for q in names)
   assert not r['first']
  else:
   v=moves[key]
   assert v['step']==r['first'] and v['changes']==r['changed'] and v['new']!=v['base']
   assert v['L']==r['clear2L'] and v['C']==r['clear2C'] and v['act']in ('1','2')
   assert v['group']==('to_Tremble'if v['new'].rstrip('+')=='Tremble'else 'other')
   out['changed']+=1;out['modifications']+=m
  k=r['reach2L']+r['reach2C'];pair=r['clear2L']+r['clear2C']
  split[k,pair]+=1
  if '?'in pair:out['unknown']+=1
  if pair=='01':out['saved']+=1
  if pair=='10':out['lost']+=1
 assert out['changed']==len(moves)
 return out,split
def ci_check(rows):
 import numpy as np
 for key,x in read(docs/'confirm-summary.json').items():
  d=Counter(r[key+'L']+r[key+'C']for r in rows if '?'not in r[key+'L']+r[key+'C'])
  n=sum(d.values());counts=[d['01'],d['10'],d['00']+d['11']]
  seed=int(hashlib.sha256(json.dumps(['nr2','read','confirm'+key],separators=(',',':')).encode()).hexdigest()[:15],16)
  draws=np.random.default_rng(seed).multinomial(n,[v/n for v in counts],30000)
  lo,hi=np.percentile((draws[:,0]-draws[:,1])/n,[2.5,97.5])
  assert abs(x['l']-lo)<1e-10 and abs(x['h']-hi)<1e-10
  print('bootstrap',key,lo,hi)
def run():
 rows=readtable('worlds-confirm');moves=readtable('first-confirm')
 idx={r['seed']:r for r in moves};assert len(moves)==len(idx)
 out,split=verify_rows(rows,idx)
 if '--test'in sys.argv:
  for i,k,bad in [(0,'hashC',rows[0]['hashL']),(1,'first','-1'),(0,'reach2C','0'),(1,'seed',rows[0]['seed'])]:
   x=rows.copy();x[i]=dict(x[i],**{k:bad})
   try:verify_rows(x,idx)
   except AssertionError:continue
   raise RuntimeError('negative control not detected')
  print('Negative controls passed')
 if '--interval'in sys.argv:ci_check(rows)
 a=read(docs/'exposure.json')
 assert (a['changed'],a['modifications'],a['unresolved'],a['net'])==(out['changed'],out['modifications'],out['unknown'],out['saved']-out['lost'])
 print('Reconciled',dict(out))
 for route in sorted(set(k for k,j in split)):
  print('reach L/C',route,'N',sum(v for (k,j),v in split.items()if k==route),'saved',split[route,'01'],'lost',split[route,'10'],'net',split[route,'01']-split[route,'10'])
 for v in readtable('subsets-confirm'):
  g=v['group']
  if g=='technical':sel=[r for r in rows if r['statusL']=='NativeFailure']
  elif g=='same':sel=[r for r in rows if r['statusL']!='NativeFailure'and r['seed']not in idx]
  else:sel=[r for r in rows if r['seed']in idx and g in ('act'+idx[r['seed']]['act'],idx[r['seed']]['group'])]
  y=Counter(r['clear2L']+r['clear2C']for r in sel)
  assert (len(sel),len(sel)-y['??'],y['01'],y['10'])==tuple(int(v[k]or 0)for k in ['rows','n','saved','lost'])
 cost=read(docs/'cost.json')['totals'];cond=read(docs/'assays.json')
 for k,x in cost.items():assert x==sum(int(v.get(k)or 0)for v in readtable('cost'))
 for k,x in cond['cost'].items():assert x==sum(int(v[k])for v in cond['conditions'].values())
 assert cost['games']==cost['Death']+cost['Boss2Clear']+cost['ActionLimit']
 assert cost['entries']==cost['games']+cost['technical']+cost['history']+cost['alias']
 assert len(readtable('unresolved'))==cost['technical']+cost['ActionLimit']
 for k,v in read(docs/'capacity-final.json')['files'].items():assert sha((here if k.endswith('.py')else docs)/k)==v
 print('New FULL fights',cost['fights']+cond['cost']['fights'])
if __name__=='__main__':
 assert __debug__
 if arch:verify(False)
 run()
