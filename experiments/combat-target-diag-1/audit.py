"""Final read-only integrity gate for this task's data and test results. Run outside the job owner."""
from pobase import *
def meters():
 items=[];free=10**16;ram=10**16;ac=True
 for f in sorted((Q/'meter').glob('*.jsonl')):
  rows=[orjson.loads(line)for line in f.read_bytes().splitlines()];j=rows[-1]
  assert j.get('drained') and not j['active'],f
  for y in rows:free=min(free,y['free']);ram=min(ram,y['ram']);ac=ac and y['ac']==1
  items.append(dict(phase=' '.join(j['args']),code=j['exit'],start=rows[0]['at'],end=j['at'],user=j['user'],kernel=j['kernel'],commit=j['jobPeakCommit'],free=min(y['free']for y in rows),ram=min(y['ram']for y in rows),nproc=j['totalProc'],active=j['active']))
 assert ac and free>75e9 and ram>=3.9e9
 table(X/'cost-jobs.csv',sorted(items,key=lambda d:d['start']))
 return dict(ac=ac,free=free,ram=ram,active_after=0,attempts=len(items),knownExceptions=[r['phase']for r in items if r['code']],cpu=sum(r['kernel']+r['user']for r in items),peakCommitted=max(r['commit']for r in items))
def checks():
 assert not ARC and not paused() and not (Q/'closed.json').exists()
 verify();jobs=meters()
 z=read(X/'identity.json')
 assert z['formal']==read(R/'configs/rep-outer-official.json')
 lock=read(X/'protocol.json')
 assert lock==read(Q/'protocol.json') and fh(X/'protocol.json')==read(X/'cold.json')['release']['protocol']
 for n,h in lock['scripts'].items():assert fh(HERE/n)==h
 assert fh(Q/'build/f2/por.exe')==lock['build'] and fh(Q/'build/key2/verify.exe')==lock['verifier']
 for tag in ('f2','key2'):
  spec=read(Q/f'build/{tag}/meta.json');resolve(spec['binary'],A)
  for n,h in spec['spec'].items():assert fh(Q/f'build/{tag}/source'/n)==h
 for n,h in read(Q/'build/core/pin.json')['new'].items():assert fh(Q/'build/core/simulation'/n)==h
 a=read(X/'independent.json');c=read(X/'cold.json');r=read(X/'primary.json')
 assert a['donors']==r['ancestors']==1024 and not r['unresolved']and r['all']==4878 and a['maxError']<1e-8
 assert c['seal']==fh(Q/'release-data.json')and all(z['full']for z in c['results'])and sum(h['alternate']for h in c['results'])==15
 assert len(read(X/'case-index.gz')['rows'])>=464
 assert read(X/'case-index.gz')['base']['protocol']==fh(Q/'protocol.json')
 assert len(read(X/'holdout.json')['primaryFlips'])==1
 allcost=Counter()
 for tag in ['pilot','timing','assign','extra','mechanisms','confirm']:
  proof=read(X/f'check-{tag}.json');orig=read(Q/f'trials/{tag}/done.json')
  ds=read(resolve(proof['index'],Q));assert orig['n']==len(ds)==proof['passed'] and not proof['unresolved']
  allcost['battles']+=len(ds);allcost['samples']+=sum(x.get('submitted',0)for x in ds)
  assert not any(x['combat']for x in ds)
  if tag=='confirm':
   allcost['acceptance']=len(ds);allcost['nestedConfirm']=sum(x.get('submitted',0)for x in ds)
 assert allcost['acceptance']==14634
 keys={};local=[]
 for tag in ['actual','lead','repeat','reserved','third']:
  p=Q/'paired'/tag
  if not (p/'results.gz').exists():continue
  views=read(Q/f'read/local-{tag}.gz')
  assert len(views)==len(read(p/'results.gz')) and all(q['ok']for q in views)
  for q in views:
   if q['key']!=None:
    m=(tag,q['n'],q['lane']);assert keys.setdefault(q['key'],m)==m
  allcost['battles']+=len(views);allcost['samples']+=sum(q['submitted']for q in views)
  local.append(dict(panel=tag,roots=len(read(p/'cases.gz')),battles=len(views),nested=sum(q['submitted']for q in views)))
 assert len(keys)==64*8+12*32
 a3=Q/'trials/third/done.json'
 if a3.is_file():
  t=read(a3);allcost['transfer']=len(t);allcost['battles']+=len(t)
  allcost['samples']+=sum(read(resolve(ref,a3.parent))['count'].get('submitted',0)for *_,ref in t)
 assert sum(c['release']['runs'].values())==allcost['battles']
 assert read(X/'recount/first-divergence.json')==read(X/'first-divergence.json')
 for f in ['AP-replay-index.csv','boss-loss-examples.csv','strata-parent.csv']:
  assert fh(X/'audit-check'/f)==fh(X/'handoff/audit'/f)
 assert read(X/'audit-check/audit.json')==read(X/'handoff/audit/audit.json')
 hist=fh(U/'snapshots/n32768.gz')
 assert hist==z['pins'][(U/'snapshots/n32768.gz').relative_to(W).as_posix()]
 assert len(read(Q/'fixed/cold1/fixed.json'))==7 and fh(Q/'fixed/cold1/fixed.json')==fh(Q/'fixed/cold0/fixed.json')
 assert read(Q/'fixed/cold0/cold.json')==read(Q/'fixed/cold1/cold.json')
 assert not list(Q.rglob('*.partial')) and not paused()
 with writer():pass
 result=dict(at=now(),start=START,head=HEAD,protocol=fh(X/'protocol.json'),identity=fh(X/'identity.json'),history=hist,
    status='research only; no training, deployment, promotion or push',review='PASS',jobs=jobs,counts=allcost,
    local=local,independentKeys=len(keys),proof=read(X/'check-confirm.json'),slate=read(X/'local-summary.json'),
    cold=len(c['results']),checkout=git('status','--short','--branch'),hours=elapsed()/3600,host=verify())
 put(X/'audit.json',result);print(now(),allcost,jobs)
if __name__=='__main__':checks()
