"""Bounded, permanent engineering exclusions. Blind allocation is never decoded."""
from pfbase import *
from pfhost import topology,meters
def fence(bits,n):
 for key in (513773,679843,1282133,1702567,7010231):
  v=n+key
  for shift,m in [(30,0xbf58476d1ce4e5b9),(27,0x94d049bb133111eb)]:v=((v^(v>>shift))*m)&((1<<64)-1)
  j=(v^(v>>31))&((1<<28)-1)
  if not(bits[j//8]&(128>>(j%8))):return False
 return True
def roster():
 from od_ids import canon
 from reader import Dataset
 gate=read(D/'live/occupancy.json');stream=read(U/'streams.json')
 assert gate==read(T/'live/occupancy.json')and gate['streams']==fh(U/'streams.json')
 assert gate['commitment']==stream['blindXL1'] and not gate['falseNegative']and gate['covered']==stream['after']==7061144
 bits=resolve(gate['file'],T).read_bytes()
 xl=load(read(Y/'partitions.json')['registry'],Y)
 assert xl['gate']==gate['file']['hash']and gate['streams']==xl['previous']and gate['covered']==xl['before']
 seen=set()
 for a in xl['worlds'].values():
  for v in a:
   z=(v['seed'],v['low32']);assert canon(v['seed'])==v and seen.isdisjoint(z)
   seen.update(z)
 assert len(seen)+xl['before']==xl['after']==7062200
 old=Dataset('pilot')
 test=[canon(old.record(i)['seed'])for i in range(64)]
 assert all(fence(bits,n) for x in test for n in (x['seed'],x['low32']))
 groups={'smoke':test[:8],'trace':test[8:16],'recovery':test[16:48],'spare':test[48:]};rejections=Counter()
 start=len(seen)
 for role,n in [('screen',128),('window',256)]+[('pair'+str(i),256)for i in range(1,5)]+[('steady',2176)]:
  rng=random.Random(int(sig(['OUTER-PERF-1',ZIPHASH,HEAD,role]),16));a=groups[role]=[]
  while len(a)<n:
   x=canon(rng.randrange(10**6,2**31));z=(x['seed'],x['low32'])
   if not all(z)or z[0]==z[1]or not seen.isdisjoint(z)or any(fence(bits,v)for v in z):
    rejections[role]+=1;continue
   assert z[1]==int(x['master'])%2**32 and x['canon']=='1NFRA3A'+str(z[0])
   a.append(x);seen.update(z)
 registry=dict(previous=fh(Y/'registry.gz'),gate=gate['file']['hash'],oldRoles=list(groups)[:4],after=xl['after']+len(seen)-start,
    before=xl['after'],blocked=rejections,worlds=groups,keys={},use='engineering only; permanently exclude from learning, model selection and confirmation, including unused tails')
 put(X/'roster.gz',registry)
 print('roster',registry['after'],rejections)
def start():
 t=clock();s=safe()
 assert not ARC and not(Q/'identity.json').exists()and not paused()
 assert git('rev-parse','HEAD')==HEAD and not git('diff','HEAD','--name-only')
 topology0=topology()
 a=read(U/'identity.json');release=read(U/'release.json');source=read(D/'source-lock.json')
 assert a['head']==od.HEAD==source['baseline']and a['official']==read(R/'configs/rep-outer-official.json')and a['battle']==read(R/'configs/rep-battle-official.json')
 assert a['limit']==2500 and a['instrument']==read(U/'build.json')['binary']
 assert source['identity']==fh(U/'identity.json')==release['identity']==(U/'identity.sha256').read_text().split()[0]
 assert source['release']==fh(U/'release.json')==(U/'release.sha256').read_text().split()[0]
 assert fh(D/'closed.json')==fh(U/'closed.json')and fh(U/'inventory.json.gz')==read(U/'closed.json')['inventory']['hash']
 assert fh(U/'snapshots/n32768.gz').startswith('1917b3e3c005db77')and len(read(U/'snapshots/n32768.gz')['worlds'])==32768
 pins=od.pins();rows=[]
 assert set(pins)==set(a['pins'])
 for k,h in a['pins'].items():
  match=pins[k]==h
  assert match or k=='sts2-rep/docs/CODEX_HANDOFF.md'
  rows.append(dict(kind='dependency',path=k,recorded=h,actual=pins[k],result='same'if match else 'updated handoff only'))
 def lock(p,h=None,kind='supplement'):
  n=p.relative_to(W).as_posix()
  digest=fh(p)
  assert digest==pins.setdefault(n,digest)and(h is None or digest==h),p
  rows.append(dict(kind=kind,path=n,recorded=h,actual=digest,result='same' if h else 'locked'))
 for k,h in release['inputs'].items():lock(U/k,h,'input')
 for k,h in release['code'].items():
  lock(T/k,h,'production');lock((D if k.startswith('handoff/')else F)/k,h,'archived')
 for p in F.iterdir():
  if p.suffix in ['.py','.rs']and p.name not in release['code']:
   lock(p,fh(T/p.name),'support')
 for line in (X/'handoff/SHA256SUMS').read_text().splitlines():
  h,name=line.split();lock(X/'handoff'/name,h,'handoff')
 for p in [U/'release.json',U/'closed.json',U/'release.sha256',T/'tmp/occupied.bits',T/'live/occupancy.json',Y/'control.json',Y/'status.json',Y/'registry.gz',Y/'partitions.json',*sorted((U/'snapshots').glob('*.gz')),resolve(read(U/'observer.json')['binary'])]:
  lock(p)
 for p in [*sorted((D/'handoff').glob('*')),D/'REPORT.md',D/'OPS.md',D/'DATA.md',D/'source-lock.json',D/'scheduling.json',D/'tables/windows.csv',D/'tables/resources.csv',*(R/'docs'/(s+'.md')for s in ['throughput-6-architecture','throughput-6-results','throughput-7-results','throughput-7.1-results','m1-core1r2-mechanism-and-c-boundary','m1-core-mcs0-complexity-survey','combat-order-design']),R/'docs/research-ledger/2026-12-23-r2/ledger.tsv']:
  lock(p,kind='reference')
 roster()
 table(X/'tables/dependencies.csv',rows)
 j=dict(head=HEAD,started=START,created=now(),git=git('status','--short','--branch'),gate='PERF engineering only',training=0,zip=ZIPHASH,
  data=source,original=a['head'],formal=a['official'],battle=a['battle'],limit=a['limit'],features=a['features'],producer=a['instrument'],
  pins=pins,roster=fh(X/'roster.gz'),home=topology0,os=str(sys.getwindowsversion()),python=sys.version,t0=s,host=meters(),seconds=clock()-t)
 put(X/'identity.json',j);put(Q/'identity.sha256',put(Q/'identity.json',j)+'\n')
 print(now(),j['seconds'],len(pins),verify())
if __name__=='__main__':
 with writer():start()
