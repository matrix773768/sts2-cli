"""In-memory mutations and an isolated, owned observer restart. No fault injection into prior data."""
from pfbase import *
import copy
from pfhost import affinity,topology
from pfsem import require
from pfcheck import register
def locktest():
 try:
  with writer():raise AssertionError('lock failure')
 except OSError as e:print(e.errno);return
def tests():
 import pfworker,second,od1_replay
 from pfrun import chain_check
 checks={}
 def error(tag,f):
  try:f()
  except (AssertionError,ValueError)as e:checks[tag]=type(e).__name__;return
  raise ValueError(tag)
 z=health();assert healthy(z)
 for flag,field,n in [('ac','ac',0),('ram','ram',3899999999),('free','free',110_000_000_000)]:
  assert not healthy(dict(z,**{field:n}));checks[flag]='stop'
 assert not healthy(dict(z,free=111_000_000_000),5_000_000_001);checks['reserve']='stop'
 assert subprocess.check_output([sys.executable,'-B',__file__,'lock']).strip()==b'13';checks['second writer']='lock refused'
 base=run_path('smoke1');p=base/'issue/000.json';order=read(p)
 for k,v in [('prior','f'*64),('seeds',order['seeds'][::-1]),('root','0'*64)]:
  error('chain '+k,lambda:chain_check(p,dict(order,**{k:v})))
 def unique(entries):
  alias=[z for x in entries for z in (x['seed'],x['low32'])]
  assert len(alias)==len(set(alias))and all(alias)
 v=read(X/'roster.gz')['worlds']['screen'];unique(v)
 error('duplicate',lambda:unique(v+v[:1]))
 error('alias',lambda:unique(v+[dict(seed=1,low32=v[0]['seed'])]))
 r=read(base/'blocks/000.gz')['records'][0];files=r['part']['files']
 error('hash',lambda:resolve(dict(files['inputs'],hash='0'*64),base))
 error('escape',lambda:access(U/'progress.json'))
 error('invalid binding',lambda:cfg(P=8,E=8))
 error('invalid overlap',lambda:cfg(buffer=3))
 a=read(base/r['ref'][2]);e=read(base/r['evidence']['path']);v,l,m=[load(files[k],base)for k in ('inputs','labels','index')]
 y=od1_replay.observe(a,True)
 second.rebuild(a,v,l,m,y)
 idx=next(i for i,x in enumerate(l['index'])if x[1]=='card'and i not in l['selected'])
 bad=copy.deepcopy(l);bad['supervision'][idx]=[[1,1,1],[1,1,1]]
 error('unselected',lambda:second.rebuild(a,v,bad,m,y))
 bad=copy.deepcopy(a);row=next(x for x in bad['world']['rows']if len(x['menu'])>1)
 row['menu'].reverse()
 error('options',lambda:od1_replay.observe(bad,True))
 bad=copy.deepcopy(a);bad['proof']['counts']['b_passed']+=1
 error('proof',lambda:second.full(bad))
 options=next(q['options']for q in e['search']if len(q['options'])>1)
 error('search order',lambda:require(options,options[::-1],a['seed']))
 bad=copy.deepcopy(a);bad['world']['settled'][0]['actions'][0][2]+=' changed'
 error('physical action',lambda:require(a,bad,a['seed']))
 return checks
def restart():
 # Use the generator's exact init hook and native child readback path, in a separate namespace.
 import multiprocessing as mp,pfworker,od1_replay
 box=Q/'inject'/str(time.time_ns())
 put(box/'start.json',dict(role='fault observer only'));put(box/'build.json',(U/'build.json').read_bytes())
 pfworker.setup(box,cfg(P=6),'r','restart',mp.Value('i',0))
 assert affinity()==255
 s=plans()['smoke'][0];a=read(run_path('smoke1')/'pilot'/f'{s}-L.gz')
 y=od1_replay.observe(a,True);old=od1_replay.channel;assert affinity(old._handle)==255
 old.terminate();code=old.wait(15);old.stdin.close();old.stdout.close()
 od1_replay.channel=None
 z=od1_replay.observe(a,True);new=od1_replay.channel
 assert new.pid!=old.pid and affinity(new._handle)==255 and y==z
 return dict(old=old.pid,new=new.pid,exit=code,mask=255,equal=sig(y),slot=box.relative_to(Q).as_posix())
def run(action):
 verify()
 if action=='restart':
  z=restart()
 elif action=='test':
  z=dict(edges=tests(),registry=register())
 elif action=='pause':
  from pfrun import lock_arm
  z=lock_arm('recover','recovery',cfg(P=6),pause_at=9)
 elif action=='parked':
  raise ValueError('inspect only via pause_check')
 else:raise ValueError(action)
 put(Q/'tests'/(action+'.json'),z);print(now(),str(z)[:500])
def pause_check():
 with writer():
  verify()
  b=run_path('recover');assert paused()and len(list((b/'pause').glob('*')))==1
  files=list((b/'pilot').glob('*.gz'))
  issues=sorted((b/'issue').glob('*.json'));complete=sorted((b/'blocks').glob('*.gz'))
  assert 9<=len(files)<32 and len(issues)==1 and len(complete)==0
  z=dict(saved=len(files),committed=len(complete),records=[bind(f,b)for f in sorted(files)+issues+complete+sorted((b/'snapshots').glob('*.gz'))])
  put(Q/'tests/dock.json',z);print('saved',len(files))
def recover_check():
 with writer():
  verify();b=run_path('recover')
  z=read(Q/'tests/dock.json')
  for r in z['records']:resolve(r,b)
  records=[r for p in sorted((b/'blocks').glob('*.gz'))for r in read(p)['records']]
  n=sum(r['time']['r'].get('restored',0)for r in records)
  assert n==z['saved']-128*z['committed']and len(records)==32 and len(list((b/'issue').glob('*.json')))==1
  assert [v['seed']for v in records]==plans()['recovery']
  put(Q/'tests/resume.json',dict(reused=z['saved'],committed=128*z['committed'],reread=n,new=32-z['saved'],unchanged=len(z['records']),issuedBlocks=1))
  print('resume',z['saved'],32-z['saved'])
if __name__=='__main__':{'lock':locktest,'dock':pause_check,'resume':recover_check}[sys.argv[1]]()
