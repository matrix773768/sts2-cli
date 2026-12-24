"""Independent final gate over the dispatch, blind split, dual receipts and authority."""
from pobase import *
import sequential,subprocess
def verify_lock():
 p=read(X/'protocol.json')
 assert fh(X/'protocol.json')==fh(Q/'protocol.json')==read(Q/'locked.json')['sha256']
 assert p['model']==fh(X/'price-extended.json')==fh(Q/'fit/extended/price.json')
 assert all(fh(HERE/n)==h for n,h in p['script'].items())
 assert all(fh(HERE/n)==fh(Q/'build/l2/overlay'/n)for n in ('light.rs','cert.rs','patch2.py','routes.rs'))
 for name,ref in p['code'].items():
  f=resolve(ref,Q);m=read(f)
  resolve(m['binary'],A)
  for k,h in m['spec'].items():assert fh(f.parent/'source'/k)==h
 g=read(resolve(p['guarded'],Q))
 assert sum(g['old'][name]!=h for name,h in g['new'].items())==3
 for base,side in ((A/'engine-builds/rep12a1-v1/simulation','old'),(Q/'build/guarded/simulation','new')):
  for n,h in g[side].items():assert fh(base/n)==h
 assert fh(X/'roster.gz')==fh(Q/'roster.gz')==p['roster']
 assert fh(P1D/'roster.gz')==read(X/'roster.gz')['previous']
 groups=read(X/'roster.gz')['worlds']
 seen=set()
 from od_ids import canon
 import poreg
 occ=read(D/'live/occupancy.json')
 bits=resolve(occ['file'],T).read_bytes()
 assert read(X/'roster.gz')['gate']==occ['file']['hash']
 for f in [Y/'registry.gz',ZD/'roster.gz',P1D/'roster.gz']:
  reg=read(f)
  for k,ls in reg['worlds'].items():
   if k not in reg.get('oldRoles',[]):
    for x in ls:seen.update([x['seed'],x['low32']])
 for ls in groups.values():
  for x in ls:
   q=(x['seed'],x['low32'])
   assert canon(x['seed'])==x and q[0]!=q[1]and seen.isdisjoint(q)and not any(poreg.fence(bits,s)for s in q)
   seen.update(q)
 assert len(seen)+occ['covered']==read(X/'roster.gz')['after']
 return p
def compare_scripts():
 r=subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'replicate.py')],capture_output=True,check=True)
 assert b'PASS 384 'in r.stdout
 put(X/'replication.md','# 独立统计复算\n\n```text\n'+r.stdout.decode().replace('\r','').strip()+'\n```\n')
 return sha(r.stdout)
def gate():
 verify()
 assert not paused()and not(Q/'closed.json').exists()
 p=verify_lock()
 assert read(R/'configs/rep-outer-official.json')==read(X/'identity.json')['formal']
 stages=read(Q/'looks/panels.json')
 assert stages==sequential.TAGS[:len(stages)]
 looks=[sequential.stage(p,stages[:j+1])for j in range(len(stages))]
 assert all(a==read(Q/f'looks/{s}.json')for a,s in zip(looks,stages))
 assert all(v['decision']=='extend'for v in looks[:-1]) and looks[-1]['decision']!='extend'
 put(X/'look-results.json',looks)
 counts={};active=[v[0]for v in p['schedule']if v[0]not in sequential.TAGS or v[0]in stages]
 for f in (Q/'plans').glob('*.json'):
  j=read(f)
  if not j['role'].startswith('confirm'):continue
  tag=f.stem;assert tag in active
  assert p['at']<=read(Q/'runs'/tag/'start.json')['at']
  assert read(Q/'runs'/tag/'start.json')['desc']['hash']==fh(f)
  assert read(Q/'runs'/tag/'build.json')['binary']==j['binary']==p['original'if j['build']=='p10'else 'build']
  z=read(Q/'review'/tag/'done.json')['tracks'][tag]
  k=z['counts'];assert z['n']==len(j['ids']) and (tag=='AD'or k['combat']==0)
  counts[tag]=dict(plan=fh(f),second=z,run=read(Q/'runs'/tag/'done.json'))
 assert set(active)==set(counts)
 assert counts['AD']['run']['n']==384 and counts['AF']['run']['n']==384
 assert sum(counts[k]['run']['n']for k in stages)==looks[-1]['n']
 cold={}
 for name in ['pilot','dev','hold','old']:
  f=Q/f'repeat/{name}/verified.json';z=read(f)
  assert z
  for r in z:resolve(r[4],f.parent)
  cold[name]=dict(rows=len(z),roots=sum(r[-1]for r in z),manifest=bind(f,Q))
 train=read(Q/'fit/extended/train.json')
 assert train['trainRoots']==131072 and train['ancestors']==2542
 assert read(Q/'fit/extended/index.gz')[:16384]==read(Q/'fit/main/index.gz')
 tcounts=Counter()
 for part in read(Q/'fit/extended/verified.json'):tcounts.update(part['counts'])
 assert not tcounts['combat']
 resources=read(X/'resources.json');assert resources['minFree']>70e9 and resources['minRAM']>=3.9e9 and resources['ac']==1
 for f in (Q/'meter').glob('*.jsonl'):
  last=orjson.loads(f.read_bytes().splitlines()[-1])
  assert last['drained'] and last['active']==0
 for t in (X/'handoff/SHA256SUMS.txt').read_text('utf8').splitlines():
  digest,name=t.split();assert fh(X/'handoff'/name)==digest
 assert not any(Q.rglob('*.partial'))
 assert len(read(X/'trigger.json'))==7
 assert not read(B/'owner.json')and read(B/'status.json')['state']=='error'and read(Y/'control.json')['action']=='pause'
 assert not any(q.startswith((' M ','M  ','A  '))for q in git('status','--short').splitlines())
 report=dict(at=now(),review='PASS',jobs=dict(meters=resources['meters'],active_after=0),stages=counts,
   history=fh(U/'snapshots/n32768.gz'),proof=fh(X/'protocol.json'),confirm=looks,cold=cold,train=tcounts,
   guard=fh(Q/'build/guarded/pin.json'),replication=compare_scripts(),health=health(),userStop='local commit only')
 out=put(X/'audit.json',report)
 progress('reviewed',audit=out)
 event('verified',audit=out)
 print(now(),out,cold['hold']['roots'],looks)
if __name__=='__main__':gate()
