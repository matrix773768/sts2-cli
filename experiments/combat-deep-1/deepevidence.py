"""Dual readers, cost ledger and cold evidence. Runs after workers have drained."""
from pobase import *
import deepreview as rr
def timings():
 from statistics import fmean
 import numpy as np
 output=[]
 for tag in rr.v2()['sequence']:
  z=read(Q/'runs'/tag/'done.json');count=z.get('physical',z['total'])
  v=Counter();times=[]
  for i in range(count):
   r=rr.lookup(tag,i);times.append(r['wallTotal']);v['summedUnitSec']+=r['wallTotal']
   if i>=z['total']:v['heldOutSec']+=r['wallTotal']
   if r['status']!='ok':
    v['unresolved']+=1
    continue
   for a in r['arms'].values():
    if a.get('status','ok')!='ok':
     v['badRecord']+=1
     continue
    v['physicalRecords']+=1
    if tag in ('more','root'):
     m=a['parent'];proofs=[a['proof']];v['projectionSec']+=a['elapsed'];v['projectionCPU']+=a['effort']
    elif tag in ('value','risk'):m=a['meta'];proofs=[];v['logicalRecords']+=len(a['names'])
    else:m=a;proofs=a.get('proof',[])
    v['searchCPU']+=m['policy'];v['nativeCPU']+=m['cpu'];v['wall']+=m['wall'];v['calls']+=m['roots']
    v['moves']+=m['transfers'];v['quotes']+=m['quotes'];v['fights']+=m['fights']
    for h in proofs:
     if h.get('cached'):v['cachedLeafChecks']+=h['requests']
     else:v['leafCheckSec']+=h['wall'];v['leafChecks']+=h['requests']
  v['otherUnitSec']=v['summedUnitSec']-v['projectionSec']-v['leafCheckSec']-v['wall']
  output.append(dict(stage=tag,physicalUnits=count,admitted=z['total'],seconds=z.get('seconds'),p50=float(np.median(times))if times else None,p95=float(np.percentile(times,95))if times else None,**v))
 table(X/'timing.csv',output)
 return output
def details():
 import recalc,deepdetails
 k=read(X/'paired.gz')
 assert (Q/'runs/risk/done.json').exists()
 results=deepdetails.details(k)
 results['timing']=timings()
 z=recalc.verify(X)
 import stratified
 import effect_chart
 put(X/'effects.svg',effect_chart.render(read(X/'estimates.json')))
 additional=stratified.summarize(X)
 put(X/'stratified.json',orjson.dumps(additional,option=orjson.OPT_SERIALIZE_NUMPY))
 table(X/'rooms.csv',additional['arms']);table(X/'weighted.csv',additional['comparisons'])
 totals={tag:read(Q/'review'/tag/'done.json')for tag in rr.v2()['sequence']}
 assert not sum(r['actor']for r in totals.values())
 assert not read(X/'effective.json')['natural']
 cold=read(Q/'cold/actual-replay.json')+read(Q/'cold/keyed-replay.json')
 cold0=dict(checks=sum(len(row['hashes'])for row in cold),records=cold)
 put(X/'double-check.json',dict(recalculated=z,cold=cold0))
 fixtures=Q/'fixtures/regress3'
 obs=read(fixtures/'observations.json')
 put(X/'checks.json',dict(engine=read(Q/'fixed/d1/cold.json'),l2=read(Q/'fixed/base/cold.json'),
      triggers=read(Q/'fixed/d1/fixed.json'),known=obs,masks=read(fixtures/'masks.json'),fixtures=read(fixtures/'done.json'),
      keytest=read(Q/'tests/key1/done.json'),verification=read(Q/'tests/verify1/done.json')))
 put(X/'results.json',dict(**results,article='COMBAT-DEEP-1',statistics=fh(X/'estimates.json'),measurements=totals,cold=cold0['checks'],pairs=len(z)))
 print(now(),len(z),cold0['checks'],{k:r['records']for k,r in totals.items()if 'records'in r})
def validate_map():
 order=read(X/'battle-order.json');done=read(X/'complete-fight.json')
 roster=read(Q/'all-eligible.gz');assert fh(Q/'all-eligible.gz')==order['eligibility']
 assert order['map']==fh(X/'fight-map.gz')==fh(Q/'fight-map.gz')
 assert order['extra']==fh(X/'root-extra.gz')==fh(Q/'root-extra.gz')and fh(X/'all-eligible.gz')==order['eligibility']
 assert order['revision']==fh(HERE/'deepstrata.py') and order['script']==fh(HERE/'deepcase.py')
 assert len(roster)==384 and 0<done['n']<=order['maximum']==384
 def token(*a):return rr.identity('v2',*a)
 assert sorted(range(384),key=lambda j:token('multi',j))[:96]==order['groups']
 assert len(rr.extensions())==order['more']and order['roots']==384+order['more']and order['K']==8
 assert sorted(set(row[0]for row in rr.extensions()))==sorted(i for i in order['groups'] if any(j==i for j,_ in rr.extensions()))
 selected=[];counts={}
 for act in (1,2):
  for room in ('Weak','Normal','Elite','Boss'):
   key=f'{act}.{room}';by={}
   for d in ['P','L']:
    entries=[]
    for i in sorted(range(384),key=lambda j:token('owner',j)):
     row=roster[i];assert row['i']==i and row['donor']==('P'if i%2==0 else'L')
     if row['donor']==d:
      js=[j for j in range(row['kept'])if row['rooms'][j]==key]
      for pos,j in enumerate(sorted(js,key=lambda a:token('slot',key,i,a))):entries.append((pos,i,j))
    by[d]=sorted(entries,key=lambda x:x[0])
   cap=min(128,sum(map(len,by.values())))
   amount={d:min(len(by[d]),64)for d in by}
   if sum(amount.values())<cap:
    d=max(by,key=lambda k:len(by[k]));amount[d]+=cap-sum(amount.values())
   counts[key]=dict(P=len(by['P']),L=len(by['L']),selectedP=amount['P'],selectedL=amount['L'])
   for d,items in by.items():
    for z,(_,i,j)in enumerate(items[:amount[d]]):selected.append((z,key,d,i,j))
 assert counts==order['counts']
 m=read(X/'fight-map.gz');assert [[i,j]for _,_,_,i,j in sorted(selected)]==m
 assert len(set(map(tuple,m)))==len(m)==done['total']==order['entries']
 ids=Counter(i for i,j in m);assert len(ids)==done['n']==order['donors']
 return dict(used=len(ids),raw=len(roster),available=sum(t['reached']for t in roster),eligible=sum(t['kept']for t in roster),
    kept=len(m),counts=counts,rootCount=order['roots'],multiplicity={str(k):v for k,v in Counter(ids.values()).items()},
    perArm={d:dict(selected=sum(n for i,n in ids.items()if roster[i]['donor']==d),contributors=sum(roster[i]['donor']==d for i in ids),
      available=sum(t['kept']for t in roster if t['donor']==d))for d in ('L','P')})
def occlusion():
 from od_ids import canon
 import roster
 original=read(P3D/'deep-exclude.gz');seen=set();masters=set()
 for s,m,l in original['rows']:seen.update((s,l));masters.add(m)
 assert len(original['rows'])==57222
 bits=resolve(read(D/'live/occupancy.json')['file'],T).read_bytes()
 added=[]
 for role,rows in rr.registry().items():
  for v in rows:
   c=canon(v['seed']);s,m,u=c['seed'],int(c['master']),c['low32']
   assert v==c and u!=s and seen.isdisjoint([s,u]) and m not in masters
   assert not roster.fence(bits,s)and not roster.fence(bits,u)
   seen.update((s,u));masters.add(m);added.append([s,m,u])
 assert len(added)==5632
 for i in range(384):
  for role in ('root','fight'):
   r=rr.lookup('supply'+role,i)
   if r['status']=='ok':assert r['seed']==rr.registry()[role][i]['seed']
 z=dict(original,previous=fh(P3D/'deep-exclude.gz'),rows=original['rows']+added,
       this=fh(X/'roster.gz'),prior=original['prior']+[fh(X/'roster.gz')],status='all reserved including unused natural and suffix; always intersect with upstream physical occupancy')
 put(X/'deep-exclude.gz',z,level=6)
 return len(z['rows'])
def records():
 rows=[];cpu=0;io=0;disk=10**15;ram=10**15;commit=0;fail=[];inactive=0;minimumAC=1
 for f in sorted((Q/'meter').glob('*.jsonl'),key=lambda v:v.stat().st_mtime_ns):
  t=[orjson.loads(x)for x in f.read_bytes().splitlines()];last=t[-1]
  assert last.get('drained')and last['active']==0
  if last['exit']:fail.append(last['args'])
  disk=min(disk,min(s['free']for s in t));ram=min(ram,min(s['ram']for s in t))
  minimumAC=min(minimumAC,min(s['ac']for s in t));commit=max(commit,max(s['jobPeakCommit']for s in t))
  sec=last['user']+last['kernel'];cpu+=sec;io+=last['write']
  rows.append(dict(stage=' '.join(last['args']),job=f.name,seconds=(datetime.fromisoformat(last['at'])-datetime.fromisoformat(t[0]['at'])).total_seconds(),start=t[0]['at'],end=last['at'],code=last['exit'],active=last['active'],cpu=sec,
        read=last['ioread'],written=last['write'],peak=last['jobPeakCommit'],minGB=min(s['free']for s in t)/1e9,hash=fh(f)))
 table(X/'jobs.csv',rows)
 return dict(n=len(rows),cpu=cpu,coreHours=cpu/3600,io=io,free=disk,ram=ram,peak=commit,active_after=inactive,exitNonzero=fail,ac=minimumAC)
def audit():
 v=verify();assert HEAD==git('rev-parse','HEAD')
 orig=read(X/'protocol.json');new=read(X/'effective.json')
 assert fh(Q/'protocol.json')==fh(X/'protocol.json')==new['amendment']['prior']
 assert fh(Q/'effective.json')==fh(X/'effective.json')==read(X/'battle-order.json')['parent']
 for k,h in orig['scripts'].items():assert fh(HERE/k)==h
 assert new['arms']==orig['arms']and new['roster']==orig['roster']==fh(X/'roster.gz')
 assert new['K_eval']==8 and new['chosen']=='M'and not new['natural']
 hist=fh(U/'snapshots/n32768.gz');assert hist==read(PD/'audit.json')['history']
 assert read(R/'configs/rep-outer-official.json')==read(X/'identity.json')['formal']
 assert not (Q/'runs/natural').exists()
 r=read(X/'results.json');assert r['pairs']>=25 and r['cold']>=60
 e=read(X/'estimates.json');assert len([v for v in e['effects']if 'lo975'in v])==2
 assert not sum(t['actor']for t in r['measurements'].values())
 summary=records();assert summary['free']>70e9
 output=dict(review='PASS',at=now(),seconds=elapsed(),history=hist,input=fh(X/'identity.json'),results=fh(X/'results.json'),
      jobs=summary,panel=validate_map(),totalExclusion=occlusion(),host=v,chosen=new['chosen'],head=HEAD,
      readers=fh(X/'double-check.json'),effective=fh(X/'effective.json'),eligibility=fh(X/'battle-order.json'))
 put(X/'audit.json',output);put(Q/'audit.json',output)
 print(now(),output['review'],output['panel'],summary['coreHours'],summary['free'])
if __name__=='__main__':audit()
