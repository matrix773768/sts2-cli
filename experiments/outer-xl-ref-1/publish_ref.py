"""Check packet integrity in a second process; capture independent CLI and recovery evidence."""
from refbase import *
def totals():
 cfg=read(Z/'identity.json');v=read(Z/'B/frozen.json');j=read(Z/'trained.json');p=read(Z/'plan.json')
 assert v['job_count']==len(j['jobs'])==15 and v['code']==fh(HERE/'audit_ref.py')
 assert p['network']==fh(R/'engine/ActOne/network.py')and p['bank']==fh(HERE/'bank_ref.py')and p['code']==fh(HERE/'train_ref.py')
 assert read(Z/'A8192/predictions.json')['code']==fh(HERE/'predict_ref.py')
 for k,h in read(Z/'bank/parity.json')['localization'].items():assert fh(R/f'localization_eng/{k}.json')==h
 assert all(verify(f,Y)for f in read(Y/'fits/n8192/complete.json')['jobs'])
 h=read(X/'history.json');assert h['code']==fh(HERE/'historical_ref.py')and h['prefix']['training']==229345 and h['prefix']['max_delta']<1e-5
 assert read(Y/'control.json')['action']=='pause'
 x=read(X/'training-roots.gz')
 copy=Z/'bank/training-roots.gz'
 if not copy.exists():put(copy,x)
 assert fh(copy)==fh(X/'training-roots.gz')
 put(X/'training-list.gz',[[r['root'],r['first'],r['both'],r['raw'],len(r['natural']),len(r['chosen']),len(r['node'])]for r in x])
 results={}
 for stage in ('A8192','B'):
  for tag,z in read(Z/f'{stage}/scores.json').items():
   verify(z['input']);verify(z['result'])
   results[stage+'/'+tag]=dict(fields=z['checked'],scorer=z['result']['hash'],command=z['command'])
 rows=[load(r)for r in j['jobs']]
 reg=[orjson.loads(s)for s in (Z/'events.jsonl').read_bytes().splitlines()]
 reads=read(Z/'A8192/aligned.json')
 checkA=read(Z/'A8192/predictions.json')
 assert set(map(tuple,[(a['path'],a['hash'])for a in checkA['files']]))and verify(reads['predictions'])
 clocks=[]
 for r in rows:
  clocks.extend(y['health']for y in r['records'])
 clocks.extend(r['health']for r in reg if r.get('health'))
 cost=dict(first=cfg['at'],last=now(),core_stages={r['job']:r['seconds']for r in reg if r['stage']=='end'},
   updates=sum(r['last']for r in rows),fit_wall=sum(q['wall']for r in rows for q in r['records']),peak_cuda=max(r['peak']for r in rows),
   free_min=min(r['free']for r in clocks),ram_min=min(r['ram']for r in clocks),ac_min=min(r['ac']for r in clocks),
   active_XL=read(Y/'control.json')['action'],attempts=[r['job']for r in reg if r['stage']=='interrupted'])
 assert cost['updates']*96==v['draws']
 if not(X/'cost.json').exists():put(X/'cost.json',cost)
 def cmd(args,cwd=HERE):
  t=subprocess.run([CPU,'-B','-X','utf8',*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
  return t.stdout.decode('utf-8')
 tests=cmd(['-m','unittest','-v'],X/'handoff');assert 'OK'in tests
 n=int(cmd(['recheck.py']).split()[2]);assert n>64000
 put(X/'audit.json',dict(base=BASE,zip='69e645378b6299c35126251d0fa3327b0e83da02b80700ab8180e2f678ee84aa',
  dependency_manifest=fh(Z/'identity.json'),original=OLD,xl=XLH,training=read(Z/'bank/training.json')['root_order'],
  parity=read(Z/'bank/parity.json'),pilot=read(Z/'bank/pilot.json'),jobs=len(rows),checks=v,draws=v['draws'],independent=n,tests=tests,compare=results))
 put(X/'design.json',dict(plan=p,seeds=cfg['seeds'],doses=cfg['doses'],shift=cfg['shift'],ci=cfg['ci'],selection=cfg['selection'],at=cfg['at'],
  inputs={k:v for k,v in cfg['pins'].items()if k.endswith(('.gz','.json','.pt'))and not k.endswith('identity.json')}))
 print(cost,n)
if __name__=='__main__':
 check();totals()
