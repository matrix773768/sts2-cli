"""No collection. Re-bind second readers, ordered plans, negative controls and reverse cold records."""
from pobase import *
import pocold,poread,poresults,poaccept,porows,copy

def negative():
 tag='Natural0Wide';root=Q/'runs'/tag
 r=read(root/'data.gz')[0];a=read(resolve(r['artifact'],root))['payload']
 calls=poread.one(a,r['cfg']);assert calls['combat']==0 and calls['submitted']>0 and calls['override']>=0
 rejected=[]
 def must_fail(name,change):
  z=copy.deepcopy(a);change(z)
  try:poread.one(z,r['cfg'])
  except AssertionError:rejected.append(name);return
  raise AssertionError(('miss',name))
 def item(b):return b['world']['por']['additional'][0]
 def sample(b):return next(y for x in b['world']['por']['additional']for batch in x['samples']for y in batch if y['verified'])
 def actor(b):
  p=b['world']['por'];p['paid'][3][1]=1;p['counts'][0]=1
 def mutate(b):b['world']['tape'][0]=-1
 must_fail('branch actor with balanced counters',actor)
 must_fail('silent actor encoding',lambda b:b['world']['por']['paid'][3].__setitem__(2,500))
 must_fail('drop full',lambda b:b.update(verification='NONE'))
 must_fail('change issued action',mutate)
 must_fail('wrong challenge key',lambda b:sample(b).update(key=0))
 must_fail('proof status',lambda b:sample(b)['proof'].update(status='failed'))
 must_fail('conditional receipt',lambda b:item(b).update(chosen=-1))
 must_fail('conditional quote',lambda b:sample(b).update(quote=-12345.))
 must_fail('unreported search',lambda b:b['result'].update(search_steps=0))
 must_fail('illegal termination',lambda b:b['proof']['boundary'].update(steps=2501))
 return dict(seed=a['seed'],tag=tag,passed=dict(calls),rejected=rejected)

def cold():
 registry={}
 def get(tag,arm,seed):
  if tag not in registry:
   registry[tag]={(x['arm'],x['seed']):x['artifact'] for x in read(Q/'runs'/tag/'data.gz') if 'artifact'in x}
  v=registry[tag][arm,seed]
  return read(resolve(v,Q/'runs'/tag)),v['hash']
 summary={}
 for label,count in dict(duels=72,early=12,earlyFight=30,samples=6,worlds=64).items():
  p=Q/'cold'/label;rows=read(p/'done.json')['rows']
  assert len(rows)==count==len({(r['seed'],r['arm'],r['idx'])for r in rows})
  for r in rows:
   j=r['idx'];k=r['arm'];t=r['tag'];s=r['seed']
   if label in ('worlds','samples','duels'):assert s in read(Q/'plans'/(t+'.json'))['seeds'][:2]
   a=read(resolve(r['proof'],p));v,h=get(t,k,s);assert h==r['port']
   b=v['payload']if j is None else v['duels'][j]
   if j is not None:assert j>=len(v['duels'])-3
   assert sig(pocold.core(a))==r['digest']==sig(pocold.core(b))
   assert a['verified']and a['verification']=='FULL'
   if label in ('worlds','samples','duels'):
    z=poread.one(a,v['config'],a.get('offset',0),j is not None)
    for key in ['roots','combat']:assert z[key]==r[key]
    assert z['submitted']==r['passed']
  summary[label]=dict(rows=count,roots=sum(x['roots']for x in rows),proof=sum(x['passed']for x in rows),arms=Counter(x['arm']for x in rows))
 for label,n in [('pilot',6),('final',22)]:
  p=Q/'formal'/label;rows=read(p/'done.json')
  assert len(rows)==n==len({(r['seed'],r['tag'])for r in rows})
  for r in rows:
   a=read(resolve(r['artifact'],p));b,_=get(r['tag'],'L',r['seed'])
   assert sig(porows.semantic(a))==r['digest']==sig(porows.semantic(b['payload']))
   assert sig(a['world']['tape'])==r['tape']and a['verified']and a['verification']=='FULL'
   if label=='final':assert r['seed']in read(Q/'plans'/(r['tag']+'.json'))['seeds'][:2]
  summary['official-'+label]=dict(rows=n,roots=sum(r['roots']for r in rows))
 return summary
def issued():
 p=Q/'runs/scale';u=read(p/'unissued.json')
 assert len(u['tickets'])==3 and fh(R/'engine/InfraFast1/pipeline.py')==u['protocol']
 assert not read(resolve(u['original'],p))['ok']
 assert read(resolve(u['fault'],p))['seed']==1239264365
 for k,h in u['tickets'].items():
  assert fh(p/k)==h
  old=read(p/k);new=read(p/'redispatch'/k)
  assert not old['ok'] and new['ok'] and 'pipeline.py", line 71' in old['reason']
  assert all(new[n]==old[n]for n in ('arm','id','seed','code','cfg'))
  resolve(new['artifact'],p)
 return list(u['tickets'])
def audit():
 plan=poaccept.verify_plan()
 z=read(X/'identity.json')
 assert read(X/'incidents.json')==read(Q/'incidents/done.json')
 assert len(read(X/'incidents.json'))==7
 assert fh(X/'roster.gz')==fh(Q/'roster.gz')==read(Q/'allocation.json')['digest']
 assert fh(U/'snapshots/n32768.gz')=='1917b3e3c005db774d3b1793a214947dc3124ee05c5261adabf4f2c3b47609e0'
 reg=read(X/'roster.gz');occ=[a[v]for g in reg['worlds'].values()for a in g for v in ['seed','low32']]
 assert len(set(occ))==len(occ)==reg['after']-reg['before']==28672
 runs={p.name for p in (Q/'runs').iterdir()}
 plans={p.stem for p in (Q/'plans').glob('*.json')}
 reviews={p.name for p in (Q/'review').iterdir()}
 assert plans-runs=={'challenge'} and runs-reviews=={'contest'} and reviews<=runs<=plans
 locked={a['tag']for a in plan['steps']};assert len(locked)==38 and locked<=reviews
 print(now(),'negative',flush=True);ng=negative()
 original=issued()
 
 print(now(),'hash + outcomes',flush=True)
 out=[];hashes={};alloc=Counter()
 for tag in sorted(reviews):
  p=Q/'runs'/tag;k=read(Q/'plans'/(tag+'.json'));u=read(p/'done.json')
  r=read(Q/'review'/tag/'done.json');hh=read(p/'build.json')['binary']
  assert k==read(p/'start.json')['desc'] and k['allocation']==fh(Q/'allocation.json') and k['identity']==fh(Q/'identity.json')
  assert u['fullRoster'] and u['complete']==r['n']==len(k['seeds'])
  assert k['seeds']==[y['seed']for y in reg['worlds'][k['role']][k['start']:k['start']+r['n']]]
  assert (tag in locked)==k['role'].startswith('confirm')
  if tag in locked:
   assert k['protocol']==fh(X/'protocol.json')and r['check']==fh(HERE/'poread.py')and r['facts']==fh(HERE/'pofacts.py')
   assert hh==plan['producer']
  if hh['path']not in hashes:hashes[hh['path']]=fh(A/hh['path'])
  assert hashes[hh['path']]==hh['sha256']
  rows=read(p/'data.gz')
  assert len(rows)==u['tickets']==len(k['seeds'])*len(k['arms'])
  assert {(x['seed'],x['arm'])for x in rows}=={(s,m)for s in k['seeds']for m in k['arms']}
  for x in rows:assert k['seeds'][x['id']]==x['seed']
  sums=poresults.audit(tag,rows);allrows=sum(sums.values(),Counter())
  out.append(dict(tag=tag,role=k['role'],fromIndex=k['start'],n=r['n'],arms=len(k['arms']),tickets=u['tickets'],build=k['build'],
      valid=allrows['raw'],unresolved=allrows['technical'],fights=allrows['fights'],submitted=allrows['submitted'],
      cap=allrows['truncated'],seedResults=u['hash'],review=fh(Q/'review'/tag/'done.json'),reader=r['check'],facts=r.get('facts','')))
  alloc[k['role']]+=u['tickets']
  del rows
 assert alloc['confirmCombat']==1536*5 and alloc['confirmWorld']==6144*4
 _,records=poresults.meters();info=list(map(orjson.loads,(Q/'events.jsonl').read_bytes().splitlines()))
 events=Counter(x['name']for x in info)
 assert events['start']==len(records)==events['end']+events['error']
 assert all(a['active']==0 and a['minAC']==1 and a['minGB']>110 and a['minRAM']>=3.9 for a in records)
 assert not any(a['exit']for a in records if a['tag']in locked)
 jobs=dict(tracked=len(records),ok=sum(not r['exit']for r in records),active_after=sum(r['active']for r in records),
  failures=[r['args']for r in records if r['exit']],seconds=sum(r['seconds']for r in records),cpu=sum(r['cpu']for r in records),
  proc=sum(r['jobs']for r in records),minGB=min(r['minGB']for r in records),minRAM=min(r['minRAM']for r in records),
  peakCommitGB=max(r['maxCommit']for r in records),maxProc=max(r['peak']for r in records),
  minAC=min(r['minAC']for r in records),write=sum(r['write']for r in records),read=sum(r['read']for r in records))
 sums=read(X/'secondary.json')['independent']
 assert sums['worldAssigned']==6144 and sums['completeCombat']==19148 and sums['draws']==9999
 assert git('rev-parse','HEAD')==HEAD or ARC
 pinned=0
 for k,v in z['pins'].items():
  f=W/k
  if ARC and k.startswith('COMBAT-POR-1-NIGHT/handoff/'):f=X/'handoff'/k.split('handoff/')[1]
  assert fh(f)==v,k
  pinned+=1
 assert read(Q/'cost/alias2/done.json')['n']==len(read(resolve(read(Q/'cost/alias2/done.json')['receipt'],Q/'cost/alias2')))
 print(now(),'cold',flush=True);recheck=cold()
 final=dict(review='PASS',head=HEAD,pins=pinned,events=events,protocol=fh(X/'protocol.json'),builds=hashes,
  jobs=jobs,tickets=alloc,rawRuns=len(reviews),confirmRuns=len(locked),negative=ng,independent=sums,abandoned=['challenge','contest'],
  unresolvedReplay=7,redispatch=original,reverse=recheck,history=fh(U/'snapshots/n32768.gz'),formalAdded=0,old=32768,
  registry=fh(X/'roster.gz'),hostStart=z['host'],results=fh(X/'results.json'),secondary=fh(X/'secondary.json'))
 if ARC:assert read(X/'audit.json')==final
 else:
  verify()
  with writer():
   assert not paused()
   put(X/'notes.json',[r for r in info if r['name']=='research'])
   table(X/'tables/reviews.csv',out);table(X/'tables/jobs.csv',records)
   put(X/'audit.json',final)
   progress('reviewed',jobs=jobs,script=fh(HERE/'poaudit.py'),audit=fh(X/'audit.json'),safety=health(),next='seal only')
 print('reviewed',now(),jobs,recheck)
if __name__=='__main__':audit()
