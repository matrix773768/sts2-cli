"""Open transitions, alternate quotes, native verification, and process tree consumption."""
from pobase import *
import numpy as np
from reader2 import fetch
def flat(tags):
 for tag in tags:
  j=read(Q/'plans'/f'{tag}.json')
  for i in j['ids']:
   yield from read(Q/'runs'/tag/'rows'/f'{i}.gz')
def agg(tags,panel):
 z=defaultdict(list);traces=defaultdict(Counter);costs=defaultdict(Counter);counts=Counter()
 for r in flat(tags):
  k=r['arm'];counts[k]+=1
  z[k].extend(t for t in r['items']if t['ok'])
  costs[k].update(r.get('check',{}))
 for tag in tags:
  if (Q/'review'/tag).is_dir():ref=tag
  elif tag in ('DV','DD'):ref='dev'
  elif tag in ('PF','PN','K0'):ref='pilot'
  else:continue
  for _,_,data in fetch(ref,tag):
   for row in data:
    for item in row['items']:
     if item['ok']:traces[row['arm']].update(item['dial'])
 main=[];detail=[]
 names='nodes roots slots firsts other edges cutoff probed memo changed gateNs lightNs diff approxErrors strict strictErrors spare1 spare2 uncertain blocked unused0 unused1 unused2 unused3'.split()
 route='proposal now maybeDeep rejected plannedSteps sharedSteps sideSteps sideRanks observedNoBarrier missing phase identity power numeric illegal cost backup linked clean shorter reveal budget admitted pendingProxy'.split()
 for k,rows in sorted(z.items()):
  q=traces[k];c=costs[k];v=Counter()
  for t in rows:
   for name in 'cpu roots gen solve transition init clones ctime choices msC cHead cRows branchwork stepsOpen legal tried empty solo noPlan ref known direct deep dupl dCost dTime dPrice dProof dChange battle work service'.split():v[name]+=t[name]
  for field,prefix,slots in [('light','lt_',names),('route','rt_',route)]:
   for label,values in zip(slots,zip(*(a.get(field,[])for a in rows))):v[prefix+label]=sum(values)
  for n in ('cpu','work','gen'):
   v[n+'Median'],v[n+'P95']=np.quantile([t[n] for t in rows],[.5,.95])
  assert v['battle']==c['combat']==0
  v['avgCPU']=v['cpu']/len(rows)
  v['avgBatch']=v['cRows']/max(1,v['cHead'])
  v['cpuPerRoot']=v['cpu']/max(1,v['roots'])
  v['openRate']=v['stepsOpen']/v['gen']
  v['ltRate']=v['lt_edges']*1e9/max(1,v['lt_lightNs'])
  v['sidePct']=v['rt_sideSteps']/max(1,v['stepsOpen'])
  v['backupPct']=(v['rt_backup']+v['rt_sideRanks'])/max(1,v['branchwork'])
  v['cleanPct']=v['rt_admitted']/max(1,v['choices'])
  v.update({'proof_'+name:amount for name,amount in c.items()})
  main.append(dict(panel=panel,arm=k,worlds=counts[k],units=len(rows),**v))
  if q:
   assert q['physical']==v['stepsOpen'] and q['roots']==v['roots']and not q['errors']
   assert q['instant']==v['direct']and q['deep']==v['deep']
   detail.append(dict(panel=panel,arm=k,**q,freeDSeconds=v['dTime'],contestDSeconds=v['dCost'],DPriceSeconds=v['dPrice'],DProofCPUSeconds=v['dProof']))
 return main,detail
def panel():
 a=[];b=[];clocks=[]
 top=read(Q/'looks/panels.json')
 for tags in [['PF'],['PN'],['K0'],['Cost'],['DV'],['AF'],['AB'],['AP'],top,['AW']]:
  u,v=agg(tags,tags[0]);a.extend(u);b.extend(v)
  for tag in tags:
   z=read(Q/'runs'/tag/'done.json')
   check=tag if (Q/'review'/tag/'done.json').exists()else ('dev'if tag=='DV'else 'pilot')
   t=read(Q/'review'/check/'done.json')['tracks'].get(tag,{}).get('seconds')
   z['reader']=t
   z['casesPerS']=z['n']/z['seconds']
   if t:
    z['caseAuditRate']=z['n']/(z['seconds']+t)
    z['combatAuditRate']=z['fights']/(z['seconds']+t)
    z['unitAuditRate']=z['n']*len(read(Q/'plans'/f'{tag}.json')['arms'])/(z['seconds']+t)
   clocks.append(z)
 table(X/'cost.csv',a);table(X/'barrier.csv',b);table(X/'throughput.csv',clocks)
 put(X/'cost.json',dict(compute=a,quotes=b,clock=clocks))
def resource():
 rows=[]
 for f in sorted((Q/'meter').glob('*.jsonl'),key=lambda t:int(t.stem.split('-')[-1])):
  a=[orjson.loads(x)for x in f.read_bytes().splitlines()];r=a[-1]
  assert r['drained']and r['active']==0
  row=dict(meter=f.name,job=' '.join(r['args']),start=a[0]['at'],end=r['at'],exit=r['exit'],cpu=r['user']+r['kernel'],
    peak=r['jobPeakCommit'],read=r['ioread'],write=r['write'],minRAM=min(v['ram']for v in a),minFree=min(v['free']for v in a),
    samples=len(a),ac=min(v['ac']for v in a),drained=True)
  rows.append(row)
 table(X/'meters.csv',rows)
 s=dict(seconds=elapsed(),sample=health(),minRAM=min(v['minRAM']for v in rows),minFree=min(v['minFree']for v in rows),peak=max(v['peak']for v in rows),
   cpuHours=sum(v['cpu']for v in rows)/3600,write=sum(v['write']for v in rows),read=sum(v['read']for v in rows),
   ac=min(v['ac']for v in rows),meters=len(rows),samples=sum(v['samples']for v in rows),nonzero=[v['job']for v in rows if v['exit']])
 put(X/'resources.json',s)
 print(s)
if __name__=='__main__':panel();resource()
