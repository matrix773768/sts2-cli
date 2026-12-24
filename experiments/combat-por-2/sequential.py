"""Conditional natural panels. Only the stated primary pair and technical completeness can release the next block."""
from pobase import *
from schedule import samples,helper
from reader2 import fetch
TAGS=['AN','AN2','AN3']
RULE=dict(totalAtLook=[256,512,1024],increment=[256,256,512],primary=['II','Safe'],
    go='Continue only with at least 99% resolved primary pairs, absolute paired difference >= 2 percentage points, and no adjusted rejection yet. At look 2 require same sign as look 1. Never exceed 1024.',
    stop='Small signal is a resource stop, not an equivalence finding. No switching arms, thresholds or ancestors. No reroll.',
    inference='Two-sided conditional exact sign tests on discordant outcomes, Bonferroni for 3 possible looks. 95% paired percentile intervals descriptive after stopping, plus 98.3333% look-wise paired intervals. Unknown bounds and complete pairs shown separately. No repeated inference on secondaries.')
def test(a,b):
 n=a+b
 return min(1.,(2*sum(math.comb(n,k)for k in range(min(a,b)+1)))/(1<<n))
def decide(n,a,b,paired,sign):
 d=(a-b)/max(1,paired)
 raw=test(a,b);p=min(1.,3*raw)
 reason='extend'
 if n>=1024:reason='cap'
 elif 100*paired<99*n:reason='technical'
 elif abs(d)<.02:reason='small'
 elif p<=.05:reason='adjusted'
 elif sign and sign*d<=0:reason='reversal'
 return dict(n=n,valid=paired,rescue=a,loss=b,d=d,p=raw,adj=p,decision=reason)
def stage(j,seq):
 wins=losses=paired=0;seen=set();index=0
 for t in seq:
  for i,s,units in fetch(t,t):
   assert i==index and s not in seen
   index+=1;seen.add(s)
   rows={u['arm']:u['items'][0]for u in units}
   assert set(rows)=={'Safe','I','II',j['decision']['nominated']}
   x,y=rows['II'],rows['Safe']
   if not x['ok']or not y['ok']:continue
   paired+=1
   wins+=x['win']>y['win'];losses+=x['win']<y['win']
 n=RULE['totalAtLook'][len(seq)-1]
 assert index==n
 return decide(n,wins,losses,paired,read(Q/'looks/AN.json')['d']if len(seq)>1 else 0)
def series_lock():
 j=read(X/'protocol.json')
 assert fh(X/'protocol.json')==fh(Q/'protocol.json')==read(Q/'locked.json')['sha256']
 assert j['sequential']==RULE
 for f in ('schedule.py','sequential.py','series.py','reader2.py','pojob.py','polab.py'):
  assert j['script'][f]==fh(HERE/f)
 return j
def run(stage_name):
 j=series_lock()
 def review(tag):
  if not (Q/'review'/tag/'done.json').exists():helper('reader2',tag,tag)
 specs={spec[0]:spec for spec in j['schedule']}
 def execute(tag):
  print(now(),tag,flush=True)
  samples(*specs[tag],*j['extras'].get(tag,[]))
  review(tag)
 if stage_name=='fight':
  for k in specs:
   if k.startswith('AN')or k=='AW':continue
   execute(k)
 elif stage_name=='natural':
  used=[]
  for k in TAGS:
   execute(k);used.append(k);look=stage(j,used)
   put(Q/f'looks/{k}.json',look);print(now(),look,flush=True)
   if look['decision']!='extend':break
  put(Q/'looks/panels.json',used)
  execute('AW')
 elif stage_name=='audit':
  used=read(Q/'looks/panels.json');assert TAGS[:len(used)]==used
  assert read(Q/f'looks/{used[-1]}.json')['decision']!='extend'
  for name,n,m,st in [('hold',3,2,['AF','AP',*used]),('old',1,2,['AB','AW'])]:
   if not (Q/'repeat'/name/'verified.json').exists():helper('repeat',name,n,m,*st)
  if not(Q/'panel/missing.json').exists():helper('panel')
 else:raise ValueError(stage_name)
def selftest():
 assert test(2,2)==1 and test(0,5)==test(5,0)==.0625
 assert decide(256,8,6,256,0)['decision']=='small'
 assert decide(256,14,6,256,0)['decision']=='extend'
 assert decide(256,20,0,256,0)['decision']=='adjusted'
 assert decide(512,18,31,512,1)['decision']=='reversal'
 assert decide(1024,105,80,1024,1)['decision']=='cap'
 assert decide(256,14,6,248,0)['decision']=='technical'
if __name__=='__main__':
 selftest()
 for name in sys.argv[1:]:run(name)
