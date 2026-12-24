"""Locked endpoint calculator. Never reads confirmation results before the full paired cohort.
Compares secondary-reader hashes and outcomes at original-ancestor granularity.
Run 'python -B -X utf8 poresults.py' in archive mode for read-only reproduction.
"""
from pobase import *
import postats
from statistics import fmean
import numpy as np
out=X/'tables'
def write_csv(name,data):
 if not ARC:table(out/(name+'.csv'),data)
 else:
  actual=list(csv.DictReader((out/(name+'.csv')).read_text('utf-8-sig').splitlines()))
  for a,b in zip(actual,data,strict=True):
   for k,v in b.items():
    if v is not None:
     if isinstance(v,float):assert math.isclose(float(a[k]),v,rel_tol=1e-9,abs_tol=1e-10),(name,k,a[k],v)
     else:assert a[k]==str(v),(name,k,a[k],v)
def proof(tag):
 t=Q/'runs'/tag
 b=Q/'review'/tag
 u=read(b/'done.json')
 assert read(t/'done.json')['hash']==fh(t/'data.gz')==u['link']
 cards={};check=defaultdict(Counter)
 for v in u['blocks']:
  for d in read(resolve(v,b)):
   assert d['order']not in cards
   cards[d['order']]=d
   for k,w in d['counts'].items():check[k].update(w)
 assert set(cards)==set(range(u['n']))
 for k,w in check.items():
  assert u['counts'][k]==w
 return check,cards
def audit(tag,rows):
 sums,cards=proof(tag)
 groups=defaultdict(list)
 for row in rows:groups[row['id']].append(row)
 for idx,items in groups.items():
  v=cards[idx];records=[]
  for a in items:
   key=a['arm']
   assert a['seed']==v['seed']
   valid=[z for z in a.get('duels',[a])if z['ok']]
   raw=v['counts'][key]
   assert len(valid)==raw.get('raw',0)
   assert sum(q['win']for q in valid)==raw.get('wins',0)
   assert sum(q['hp']for q in valid)==raw.get('endingHP',0)
   assert sum(q['battle']for q in valid)==raw.get('combat',0)
   for z in valid:records.append((z['seed'],z['id'],key,z['tape'],z['win'],z['hp']))
  assert sig(records)==v['sig'],(tag,idx)
 return sums
def meters():
 by=defaultdict(list);records=[]
 for p in sorted((Q/'meter').glob('*.jsonl')):
  info=[orjson.loads(v)for v in p.read_bytes().splitlines()]
  a,b=info[0],info[-1];keys=b['args']
  assert b['drained']and b['active']==0 and all(v['leader']==b['leader'] for v in info)
  row=dict(op=keys[0],tag=keys[1]if len(keys)>1 else '',args=' '.join(keys),start=a['at'],end=b['at'],
      seconds=b['t']-a['t'],cpu=b['kernel']+b['user'],rawUser=b['user'],rawKernel=b['kernel'],exit=b['exit'],write=b['write'],read=b['ioread'],
      minGB=min(v['free']for v in info)/1e9,minRAM=min(v['ram']for v in info)/1e9,minAC=min(v['ac']for v in info),
      maxCommit=max(v['jobPeakCommit']for v in info)/1e9,peak=max(v['active']for v in info),active=b['active'],jobs=b['totalProc'],
      file=p.name)
  records.append(row)
  by[tuple(keys[:2])].append((row,a['t'],b['t']))
 return by,sorted(records,key=lambda r:r['start'])
def slots(t,idx):
 list1=idx['porun',t];list2=idx['pocheck',t]
 assert list1[-1][0]['exit']==list2[-1][0]['exit']==0
 for x in list2:assert x[0]['args']=='pocheck '+t
 head=list1[0][1];end=list2[-1][2]
 first=sum(x[0]['seconds']for x in list1)
 other=sum(x[0]['seconds']for x in list2)
 assert end>=head+first+other-.01
 return dict(fullWall=end-head,mainWall=first,readerWall=other,
   mainCPU=sum(x[0]['cpu']for x in list1),readerCPU=sum(x[0]['cpu']for x in list2),starts=len(list1))
def wall(blocks,by):
 result=[];trials=[]
 for i,t in enumerate(blocks):
  g=read(Q/'review'/t['tag']/'done.json')['counts']
  k,=t['models'];v=g[k]
  ti=slots(t['tag'],by)
  m=v['raw'];b=v['fights'];a=v['realSteps']
  trials.append(dict(block=t['start']//t['n'],position=i%4,tag=t['tag'],arm=k,n=t['n'],full=m,technical=t['n']-m,terminal=m-v['truncated'],
             fights=b,steps=a,wins=v['wins'],fullRate=m/ti['fullWall'],**ti))
 for k in ['L','Wide','Focus96','Line']:
  subset=[a for a in trials if a['arm']==k]
  total=Counter()
  for a in subset:total.update({s:y for s,y in a.items()if s not in ('block','position','tag','arm','fullRate')})
  den=total['fullWall']
  result.append(dict(arm=k,**total,mainRate=total['full']/total['mainWall'],fullRate=total['full']/den,
       terminalRate=total['terminal']/den,fightsSec=total['fights']/den,stepsSec=total['steps']/den,
       jobCores=(total['mainCPU']+total['readerCPU'])/den,jobCost=(total['mainCPU']+total['readerCPU'])/total['full'],
       minRate=min(a['fullRate']for a in subset),maxRate=max(a['fullRate']for a in subset)))
 for z in result:z['speedup']=z['fullRate']/result[0]['fullRate']
 write_csv('timing-blocks',trials);write_csv('timing',result)
 return result
fields='gen roots stepsOpen cpu policy wall turns potions entry net fights steps battle branch branchwork enc fwd solve init clones transition branchsec choices bad empty solo ref noPlan longest submittedB submittedC appliedB appliedC dSubmitted dRejected dChange dWidth dPrice dProof dTime cHead cRows calls outside act1 hp'.split()
names=['outside','root','queued','reference','otherOpen','B_force','B_roll','misc','C_force','C_roll','reserved','D_force','D_roll']
def describe(ds,kind,v,k):
 g=[d for d in ds if d['arm']==k]
 z=[d for d in g if d['ok']]
 assert v['wins']==sum(a['win']for a in z) and v['raw']==len(z)
 alln=len(g);n=len(z)
 row=dict(panel=kind,arm=k,issued=alln,proved=n,observedAncestors=len(set(a['seed']for a in z)),unresolved=alln-n,
  wins=v['wins'],rate=v['wins']/alln,rateProved=v['wins']/n,bound=(v['wins']+alln-n)/alln,cap=v['truncated'],
  death=sum(r['status']=='Death'for r in z),actual=v['all_actual'],badOpen=v['bad'],rootN=v['roots'],D=v['additional'],
  reactive=v['d_quoted'],contest=v['duels'],contestsChanged=v['displaced'],bProof=v['bPassed'],cProof=v['cPassed'],dProofN=v['dPassed'],
  rejected=v['rejected'],plan=v['ended_plan'],alt=v['ended_alternative'],default=v['ended_base'],branchN=v['branches'],
  allForward=v['combat'],outsideN=v['outside'],unpriced=v['unpriced'],rootZero=v['offers_empty'],rootOne=v['offers_only'],
  canFinish=v['canFinish'],sameTurn=v['sameTurn'],finishButLost=v['endLoss'],chain3=v['repeatDelay'],long140=v['over140'],
  challengeSec=v['ns_contest']/n/1e9,guardHive=v['hidden_guard'],guardZone=v['zone_guard'],Batches=v['coalescedBatches'],
  Fcount=v['hardTarget'],maxBattle=max(a['longest']for a in z),physical=countphysical(z))
 row.update({h:fmean(a[h]for a in z)for h in fields if h in z[0]})
 if k in ('Wide','Focus96'):assert row['allForward']==row['branchN']==0 and v['co_paid']==0
 assert row['rejected']+row['bProof']+row['cProof']+row['dProofN']==v['samples']
 role=[]
 for i,label in enumerate(names):
  vals=[v[f'paid{i}_{h}']for h in ('orders','actor','encode','fwd','solve')]
  if not any(vals):continue
  total,calls,enc,fwd,solve=vals
  role.append(dict(panel=kind,arm=k,role=label,orders=total,actor=calls,byUnit=calls/n,perEncounter=calls/v['fights'],
        encode=enc/1e9,forward=fwd/1e9,solve=solve/1e9,actorMs=(enc+fwd)/n/1e6,solveMs=solve/n/1e6))
 assert sum(t['actor']for t in role if t['role']!='outside')==row['allForward']
 return row,role
def countphysical(z):return sum(a['steps']for a in z)
def effect(g,k,ref,kind,part='all',condition=None,draws=9999):
 pairs=postats.paired(g,k,condition,ref=ref)
 valid=[(a,b)for a,b in pairs if a['ok']and b['ok']]
 if not pairs or not valid:return None
 keys=['win','hp','potions','policy','gen','cpu','stepsOpen','fights']
 if kind=='combat':keys+=['turns']
 delta=postats.cluster(valid,keys,draws=draws)
 n=len(valid);al=len(pairs)
 rec=dict(panel=kind,part=part,arm=k,reference=ref,pairs=al,proved=n,unresolved=al-n,
  clusters=len(set(a['seed']for a,b in valid)),control=sum(a['win']for a,b in valid),chosen=sum(b['win']for a,b in valid),
  added=sum(a['win']<b['win']for a,b in valid),lost=sum(a['win']>b['win']for a,b in valid),same=sum(a['tape']==b['tape']for a,b in valid),
  allBase=sum(int(a['ok'])and a['win']for a,b in pairs),allAlt=sum(int(b['ok'])and b['win']for a,b in pairs))
 b0=rec['allAlt']-rec['allBase']
 rec.update(allRate=b0/al,lower=(b0-sum(not a['ok']for a,b in pairs))/al,upper=(b0+sum(not b['ok']for a,b in pairs))/al)
 for h,(d,l,u)in delta.items():
  rec[h]=d;rec[h+'_lo']=l;rec[h+'_hi']=u
 assert abs(rec['win']-(rec['added']-rec['lost'])/n)<.000001
 if n!=al:
  q=[(dict(seed=a['seed'],win=int(a['ok'])and a['win']),dict(seed=b['seed'],win=int(b['ok'])and b['win']))for a,b in pairs]
  _,l,u=postats.cluster(q,['win'],draws=draws)['win']
  rec.update(itt_lo=l,itt_hi=u)
 else:rec.update(itt_lo=rec['win_lo'],itt_hi=rec['win_hi'])
 return rec
def details(seq):
 counts=defaultdict(Counter);g=[]
 for step in seq:
  tag=step['tag']
  rows=read(Q/'runs'/tag/'data.gz')
  for k,z in audit(tag,rows).items():counts[k].update(z)
  g.extend(dict(v,arm=r['arm'],source=tag)for r in rows for v in r.get('duels',[r]))
 return counts,g
def measured(pg,roles):
 agg=[];charges=[];effects=[];tally={};enc=[]
 for label,seq in pg.items():
  totals,g=details(seq)
  tally[label]=totals
  for k in roles:
   u,r=describe(g,label,totals[k],k);agg.append(u);charges.extend(r)
  if label=='donor':continue
  for k,m in [('Wide','L'),('Focus96','L'),('Line','L'),('Wide','Focus96'),('Wide','Line')]:
   effects.append(effect(g,k,m,label))
  if label=='combat':
   for act in (1,2):
    for room in ('ordinary','Elite','Boss'):
     def filt(z):return z.get('act')==act and (z['room']==room if room!='ordinary'else z['room']not in ('Elite','Boss'))
     effects.append(effect(g,'Wide','L',label,f'A{act}/{room}',filt))
   for a,b in postats.paired(g,'Wide',ref='L'):
    if a['ok']and b['ok']:
     enc.append(dict(seed=a['seed'],enc=a['encounter'],delta=b['hp']-a['hp'],win=b['win']-a['win'],pot=b['potions']-a['potions']))
 enemies=[]
 for name in sorted(set(v['enc']for v in enc)):
  y=[v for v in enc if v['enc']==name]
  enemies.append(dict(name=name,pairs=len(y),ancestors=len(set(v['seed']for v in y)),deltaHP=fmean(v['delta']for v in y),netWins=sum(v['win']for v in y),
    better=sum(v['delta']>0 for v in y),worse=sum(v['delta']<0 for v in y),pot=fmean(v['pot']for v in y)))
 write_csv('enemies',enemies);write_csv('roles',charges)
 write_csv('endpoints',agg);write_csv('paired',effects)
 if not ARC:put(out/'reader-sums.json',tally)
 else:assert read(out/'reader-sums.json')==tally
 for a in agg:print(a['panel'],a['arm'],a['proved'],a['unresolved'],a['wins'],a['rate'],a['hp'],a['allForward'],a['policy'],a['cpu'])
 for e in effects:
  if e['part']=='all':print(e['panel'],e['arm'],e['reference'],[e[k]for k in 'added lost allRate itt_lo itt_hi hp hp_lo hp_hi'.split()])
 return agg,effects
def run():
 prot=read(X/'protocol.json')
 assert read(Q/'freeze/ready.json')['protocol']==fh(X/'protocol.json')
 tabs=prot['steps']
 for t in tabs:
  tag=t['tag']
  assert (Q/'review'/tag/'done.json').is_file(),tag
  assert read(Q/'plans'/(tag+'.json'))['protocol']==fh(X/'protocol.json')
 d=[s for s in tabs if s['tag'].startswith('Donor')]
 b=[s for s in tabs if s['tag'].startswith('Battle')]
 w=[s for s in tabs if s['tag'].startswith('Natural')]
 meta,_=meters()
 timing=wall(w,meta)
 print([(v['arm'],v['fullRate'],v['speedup'])for v in timing])
 totals,rows=details(d);count=totals['L']
 donors=dict(assigned=prot['m'],verified=count['raw'],unresolved=prot['m']-count['raw'],reached=count['fights'],settled=sum(r['closed']for r in rows if r['ok']),cap=count['truncated'])
 del rows
 agg,effects=measured(dict(combat=b,natural=w),prot['armOrder'])
 assert all(r['issued']==(donors['settled']if r['panel']=='combat'else prot['n'])for r in agg)
 value=dict(protocol=fh(X/'protocol.json'),donors=donors,results=agg,paired=effects,timing=timing)
 if not ARC:put(X/'results.json',value)
 elif read(X/'results.json')!=value:raise AssertionError('summary')
 print(now(),donors)
if __name__=='__main__':run()
