"""Reconcile the jobs, align panels, and close engineering evidence before packaging."""
from pfmetrics import *
from pfsem import require
from pfhistory import anchors
def joblogs():
 rows=[];fail=[]
 for p in sorted((Q/'meter').glob('*.jsonl')):
  lines=p.read_bytes().splitlines();first=orjson.loads(lines[0]);last=orjson.loads(lines[-1])
  assert last['drained']and last['active']==0
  if last['exit']==0:m=job(p);m['sha256']=m.pop('log')['hash']
  else:
   fail.append(p.name)
   m=dict(start=first['t'],end=last['t'],seconds=last['t']-first['t'],cpu=last['kernel']+last['user'],peak=last['jobPeakCommit'],drained=True,sha256=fh(p),free=last['free'],ram=last['ram'])
  rows.append(dict(name=p.name,command=' '.join(first['args']),started=first['at'],stopped=last['at'],exit=last['exit'],**m))
 rows.sort(key=lambda m:m['start'])
 assert all(l['end']<=r['start']for l,r in zip(rows,rows[1:]))
 return rows,fail
def timing(rows):
 return dict(jobs=len(rows),seconds=sum(x['seconds']for x in rows),cpuHours=sum(x['cpu']for x in rows)/3600,
    high=max(x['peak']for x in rows),ram=min(x['ram']for x in rows),free=min(x['free']for x in rows),
    active_after=sum(not x['drained']for x in rows),exit=Counter(x['exit']for x in rows))
def shadow(label,sub):
 path=Q/'shadow'/label/sub
 runs=read(path/'results.gz')
 x=read(path/'design.json')
 assert x['order']==plans()['trace']and len(runs)==len(x['modes'])
 out=[]
 for k,rows in zip(x['modes'],runs,strict=True):
  counter=Counter()
  assert len(rows)==8 and sorted(x['order'])==[r['seed']for r in rows]
  for v,ref in zip(rows,runs[0],strict=True):
   assert v['trace']==ref['trace']and v['signature']==ref['signature']
   resolve(v['evidence'],path/k)
   for key in v['probe']:resolve(key,path/k)
   counter.update(v['tally'])
  out.append(dict(mode=k,n=len(rows),**{n:sum(v[n]for v in rows)for n in ('elapsed','cpu','steps','native','rootsN','transitions','fights')},
   **{n:sum(v['store'][n]for v in rows) for n in ('compress','save')},**counter))
 return out
def cold(tag):
 rows=read(Q/'official'/tag/'review.json')
 expected=read(run_path(tag)/'start.json')['keys'][:8][::-1]
 assert expected==[r['seed']for r in rows]
 stats=Counter();rooms=Counter()
 for r in rows:
  resolve(r['trace'],Q)
  z=r['coverage'];rooms.update(z['rooms'])
  for k in ['hands','search','actor_fallback','other_card','potions']:stats[k]+=z[k]
  stats['bag_refills']+=len(z['empty_to_bag']);stats['steps']+=r['steps'];stats['fights']+=r['battles']
 return dict(stats=stats,rooms=rooms,tag=tag,order=expected)
def common(tags):
 out=Counter()
 for t in tags:out.update(audited(t)['summary']['counts'])
 return out
def compile_report(label,sub,tag):
 verify()
 jobs,errors=joblogs();stats=timing(jobs)
 choice=read(X/'selection.json');assert choice==score()
 assert not paused()
 selected=choice['config']
 steady=audited('steady')
 assert steady['summary']['config']==selected and steady['summary']['epochs']==2
 e=[read(p)for p in sorted((run_path('steady')/'epochs').glob('*.json'))]
 assert [(v['first'],v['stop'])for v in e]==[(0,16),(16,17)]
 history=read(Q/'history.json');assert history['complete'] and history['inventory']==fh(U/'inventory.json.gz')
 assert history['snapshots']==anchors()[2]
 checks={k:read(Q/f'tests/{k}.json')for k in ['test','restart','resume','tails']}
 assert checks['test']['registry']['training']==0 and checks['restart']['mask']==255
 assert checks['resume']['issuedBlocks']==1
 assert len(checks['tails'])==steady['summary']['unresolved']
 for arm in ['P','repeat','H','Hq']:compare('U',arm)
 compare('windowA','windowB')
 from pfsem import compare as confirm
 confirm('recover',True)
 assert len(steady['worlds'])==2176
 checks['rejected']=read(Q/'official/rejected/review.json')
 checks['reject_mutations']=read(Q/'tests/quote-negatives.json')
 assert sum(r['battles']for r in checks['rejected'])==42
 for kind,n in [('b',8),('c',72)]:assert sum(x.get(kind+'_rejected',0)for x in steady['worlds'])==n
 docs,win=dump()
 table(X/'tables/jobs.csv',jobs);from pfobserved import inspect
 diag=inspect();table(X/'tables/shadow.csv',diag)
 put(X/'history.json',history);put(X/'design.json',{p.stem:read(p)for p in (Q/'design').glob('*.json')})
 put(X/'tables/cold.json',read(Q/'official'/tag/'review.json'))
 put(X/'tables/native.json',native())
 put(X/'tables/checks.json',checks)
 refs=[dict(tag=t,**bind(Q/f'audits/{t}.gz',Q))for t in SCREENS+ORDER+['steady','recover','smoke1']]
 table(X/'tables/receipts.csv',refs)
 roll=steady['summary']
 a=dict(review='PASS',scope='formal engineering comparisons and recovery; shadow counters unavailable',identity=fh(X/'identity.json'),training=0,unchanged_OD1=32768,
  recommend='candidate'if choice['eligible']else 'reference',choice=fh(X/'selection.json'),
  numerator=roll['n'],denominator=roll['issued'],steady=roll,cycle=e,validation=cold(tag),jobs=stats,jobFailures=errors,
  recordHash=fh(X/'tables/receipts.csv'),per_arm=common(['B1','B2','B3','B4']),population=common(SCREENS+ORDER+['steady','recover','smoke1']),
  diagnostics=diag,history=fh(Q/'history.json'),windows=win,resource=safe(),at=now())
 put(X/'audit.json',a);print(now(),a['recommend'],a['numerator'],stats,'unsuccessful',errors)
if __name__=='__main__':
 with writer():compile_report(*sys.argv[1:])
