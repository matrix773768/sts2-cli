"""Read the new receipts from immutable paths. No transaction operations or imports of mutators."""
from pathlib import Path
from collections import Counter,defaultdict
import sys,os,gzip,hashlib,json
HERE=Path(__file__).resolve().parent
R=HERE.parents[1]
W=R.parent
J=W/'storage-7/run01'
A=W/'sts2-assets/experiment-logs'
KIT=W/'CombatLab25/kit/COMBAT-SOLVE-8-NIGHT'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for data in iter(lambda:f.read(1<<20),b''):h.update(data)
 return h.hexdigest()
def doc(p):
 p=J/p
 with (gzip.open(p,'rb')if p.suffix=='.gz'else p.open('rb'))as f:
  v=f.read(125000000)
  assert not f.read(1)
 return json.loads(v)
def records(live=False,detail=False):
 assert __debug__ and J.resolve()==J
 phases=sorted(p.parent for p in J.glob('*/00000.intent.gz'))
 assert phases and J/'graph'in phases
 seen=set();events={};sums=Counter();refs={};stats={};amount=Counter();etc={}
 for d in phases:
  name=d.name
  source=J/(name+'.plan.gz')
  plan=doc(source);ph=sha(source)
  archive=name=='graph'
  if archive:assert ph=='f4537a4e727683e20e76a38b25ef142600decec478f7af6386d650c271591cab'
  else:
   proof=doc(name+'.approved.json')
   assert proof['plan']==ph and proof['count']==len(plan['rows'])and proof['scope']==sha(J/'scope.json')
   for k,h in plan['anchors'].items():assert refs.setdefault(k,h)==h
  assert plan['mode']==('pack'if archive else 'drop')
  assert plan['scope'if archive else 'inputs']==sha(J/'scope.json')and plan['begin'if archive else 'opening']==sha(J/'begin.json')
  hashes={k.relative_to(J).as_posix():sha(k)for k in d.iterdir()}
  nb=len(list(d.glob('*.check')))
  assert nb==len(list(d.glob('*.ok.gz')))==len(list(d.glob('*.intent.gz')))>0
  n=0;t=Counter()
  for i in range(nb):
   base=d/f'{i:05d}.intent.gz';success=d/f'{i:05d}.ok.gz';check=d/f'{i:05d}.check'
   intent=doc(base);bill=doc(success);note=doc(check)
   assert intent['plan']==ph and bill['link']==sha(base)and note['hash']==sha(success)
   assert intent['batch']==i==bill['batch'] and intent['first']==n==note['first']
   assert intent['elapsed']<4200 and bill['elapsed']<4200
   original=intent['group'if archive else 'originals']
   assert note['count']==len(original)==len(bill['paid'if archive else 'removed'])>0
   gross=0
   for ix,x in enumerate(original):
    row=plan['rows'][n];ref=row if archive else row[0]
    k=x[0]
    assert x[1]=='6602bf33' and x[3]==1 and x[:3]+x[4:]==ref[:3]+ref[4:]
    assert k not in events and x[2]not in seen and k==Path(k).as_posix() and ':'not in k and '..'not in k.split('/')
    assert k.startswith('sts2-assets/experiment-logs/')and k not in refs
    assert not any(tag in k.casefold()for tag in ('combat-solve','outer-bv-','outer-xl','outer-data-','panel-access','combat-night-','combat-por','/training/','/training-','/labels/'))
    assert len(x[-1])==64
    if archive:
     y=bill['paid'][ix]
     assert y[:5]==x[:5]and y[5]<=x[5]and y[6]==x[6]|2048 and y[7:]==x[7:]
     assert k.startswith('sts2-assets/experiment-logs/combat-optimal-5/run01/')and k.endswith('.txt')
     if live:assert sha(W/k)==y[-1]
     delta=x[5]-y[5];t['compressed']+=delta
    else:
     y=None
     assert bill['removed'][ix]==k and all(v in refs for v in row[1])
     assert not k.endswith(('.rs','.py','.toml','.lock','.md','.csv','.ps1','.cs'))
     if live:assert not os.path.lexists(W/k)
     delta=x[5];t['deleted']+=delta
    t['input']+=x[5];t['files']+=1;t['saved']+=delta;gross+=delta
    events[k]=(x,y);seen.add(x[2]);n+=1
   assert gross==note['net']==bill['savings'if archive else 'amount']
   etc[name]=[intent['at'],bill['at'],note['at']]
  assert 0<n<=len(plan['rows'])
  t.update(planned=len(plan['rows']),batches=nb)
  stats[name]=dict(t);sums.update(t)
 assert not set(refs).intersection(events)
 if live:
  for k,h in refs.items():assert sha(W/k)==h,k
 return dict(stats=stats,totals=dict(sums),last=etc,checks=len(refs)),events
def review(deep=False):
 ticket=doc(HERE/'receipt.json')
 assert sha(J/'closed.json')==ticket['seal']
 summary=doc('closed.json')
 for base,refs in [(J,summary['external']),(R,summary['delivery']),(KIT,summary['kit'])]:
  for k,h in refs.items():assert sha(base/k)==h,k
 cost,events=records(deep)
 assert cost==doc('settle.json')['receipt']
 v=doc('balance.json')
 assert v['changes']==len(events)==cost['totals']['files']
 assert v['initial']-v['final']==cost['totals']['saved']==ticket['gross']
 assert v['initial']-v['final']-ticket['new_bytes']==ticket['net']
 assert ticket['gap']==max(0,50000000000-ticket['net'])
 assert v['unresolved']==[] and bool(ticket['met'])==(ticket['gap']==0)
 print(cost['totals'],ticket['net'],ticket['gap'],ticket['seal'])
if __name__=='__main__':review('--live'in sys.argv)

