"""Tables from the second reader; explicit denominators and separate step and ancestor metrics."""
from foundation import *
import od1_stats
def digest(groups):
 status=defaultdict(list);total=defaultdict(Counter);panel=defaultdict(Counter);rooms=defaultdict(Counter);reasons=Counter()
 for row in groups:
  k=row['role'];status[k].extend(row['dispositions'])
  for scope,nums in row['summary'].items():total[k,scope].update(nums)
  for scope,act,boss,cnt in row['panel']:panel[k,scope,act,boss].update(cnt)
  for scope,act,boss,room,cnt in row['rooms']:rooms[k,scope,act,boss,room].update(cnt)
  for scope,act,kind,why,n in row['calls']:reasons[k,scope,act,kind,why]+=n
 status['combined']=status['legacy']+status['training']
 for source in ['legacy','training']:
  for scope in ['qualified','unresolved']:
   if total.get((source,scope)):total['combined',scope].update(total[source,scope])
 def divide(a,b):return a/b if b else None
 arows=[od1_stats.outcomes(k,z)for k,z in status.items()if z]
 brows=[]
 for (role,scope),c in sorted(total.items()):
  if not c['assigned']:continue
  brows.append(dict(group=role,scope=scope,zero_rate=divide(c['zero_projected'],c['assigned']),support_rate=divide(c['supported'],c['menus']),skip_rate=divide(c['skips'],c['menus']),projectable_skip_rate=divide(c['projectable_skips'],c['supported']),**dict(c)))
 prows=[dict(group=k,scope=s,act=a,publicBoss=b,**dict(c))for (k,s,a,b),c in sorted(panel.items())]
 rrows=[dict(group=k,scope=s,act=a,publicBoss=b,room=r,**dict(c))for (k,s,a,b,r),c in sorted(rooms.items())]
 frows=[dict(group=k,scope=s,act=a,kind=j,reason=t,count=n)for(k,s,a,j,t),n in sorted(reasons.items())]
 urows=[]
 for k,arr in status.items():
  if k=='combined':continue
  d=[i for i in arr if not i['ok']]
  for j in d:urows.append(dict(group=k,**j))
 return dict(outcomes=arows,coverage=brows,boss=prows,room=rrows,reasons=frows,unresolved=urows)
def resources():
 rows=[]
 for file in sorted((U/'meter').glob('*.jsonl')):
  a=[orjson.loads(b)for b in file.read_bytes().splitlines()if b]
  if not a:
   rows.append(dict(run=file.name,exit='before first meter sample'));continue
  end=a[-1]
  rows.append(dict(run=file.name,cmd=' '.join(end['args']),exit=end.get('exit'),started=a[0]['at'],end=end['at'],core_s=end['user']+end['kernel'],
    free_min=min(z['free']for z in a),available_ram_min=min(z['ram']for z in a),job_commit_peak=max(z['jobPeakCommit']for z in a),
    active_peak=max(z['active']for z in a),gpu_mib_peak=max((z.get('gpuMiB')or 0)for z in a),ac_min=min(z['ac']for z in a),written=end['write']))
 return rows
def speed(admit):
 out=[]
 for k in ['pilot','development','legacy','training']:
  blocks=[z for z in admit if z['role']==k]
  for index in range(0,len(blocks),16):
   batch=blocks[index:index+16];s=sum(r['seconds']for r in batch);n=sum(r['accepted']for r in batch)
   out.append(dict(role=k,first=batch[0]['offset'],last=batch[-1]['offset']+batch[-1]['paths'],n=n,materializationWall=s,per_sec=n/s,at=batch[-1]['at']))
 return out
def audit_cold():
 rows=[]
 for name in ['development','legacy','fresh']:
  v=read(X/'live'/f'{name}-cold.json')
  assert v['source']==fh(HERE/'od1_restore.py') and v['observer']==fh(U/'observer.json')
  ds=od1_stats.Dataset(name)
  for g in v['checks']:
   r=ds.record(g['position']);count=r['read']['counts']
   assert g['snapshot']==ds.hash and g['raw']==r['ref'][3]and g['signature']==r['read']['signature']
   assert len(g['rooms'])==r['audit']['battles']and sum(x[2]for x in g['rooms'])==g['steps']
   for i,s in enumerate('bc'):assert sum(x[i+4]for x in g['rooms'])==count.get(s+'_passed',0)
   rows.append(dict(source=name,index=g['position'],rooms=len(g['rooms']),actions=g['steps'],B=count.get('b_passed',0),C=count.get('c_passed',0),signature=g['signature'],hands=g['hands']))
 return rows
def analyze(final=False):
 import od1_origins,od1_reconcile
 audit,byblock,admit=od1_reconcile.reconcile(final)
 reviews=od1_stats.check_all(4)
 if final:assert sorted(row['block']['hash']for row in reviews)==sorted(z['hash']for z in admit)
 tables=digest(reviews)
 tables.update(sources=od1_origins.collect(),history=byblock,admission=admit,windows=speed(admit),resources=resources())
 if final:
  tables['cold']=audit_cold()
  for p in (X/'live').glob('*.json'):
   if p.name=='occupancy.json'or p.name.endswith('-cold.json'):continue
   v=read(p);assert v['before']['head']!=v['after']['head']and v['before']['digest']==v['after']['digest']
  for z in tables['outcomes']:
   if z['group']=='combined':assert z['complete']==TARGET
   else:assert z['assigned']==audit['roles'][z['group']]['total']
  for k,v in tables.items():table(X/'tables'/(k+'.csv'),v)
  put(X/'audit.json',audit)
  put(X/'summary.json',dict(outcomes=tables['outcomes'],coverage=tables['coverage'],evidence=sig([a['worldEvidence']for a in reviews]),release=fh(U/'release.json')))
  print('independent',len(admit),len(reviews),now())
 else:
  print([(z['group'],z['assigned'],z['complete'])for z in tables['outcomes']])
if __name__=='__main__':analyze(sys.argv[-1]=='final')
