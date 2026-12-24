"""Failure-only observation. No accepted replay, policy change, sample replacement or outcome.
The diagnostic binary must differ from the locked P10 source only by the terminal panic dump.
"""
from pobase import *
import polab,poentry,poeval,importlib
def build():
 import popatch,pobuild
 path=Q/'build/p10';meta=read(path/'meta.json')
 saved=popatch.overlay
 def diagnostic(src):
  files=saved(src)
  key='src/bin/collect.rs'
  files['src/bin/por.rs']=(path/'overlay/por.rs').read_bytes()
  assert all(sha(b)==meta['spec'][name]for name,b in files.items())
  t=files[key].decode('utf8')
  left=t.index('if reached!=Some(&expected) && pc.on {')
  right=t.index('assert_eq!(&expected,reached.expect("planned C missing"));',left)
  dump=t[left:right].replace('if reached!=Some(&expected) && pc.on {','if pc.watch && (!ended || actual!=expected) {').replace('"reached":reached','"reached":Value::Null')
  files[key]=popatch.splice(t,'assert!(ended);assert_eq!(expected,actual);',dump+'assert!(ended);assert_eq!(expected,actual);').encode()
  return files
 popatch.overlay=diagnostic
 try:pobuild.run('faultTrace')
 finally:popatch.overlay=saved
 comp=read(Q/'build/faultTrace/meta.json')
 assert [k for k,v in meta['spec'].items()if comp['spec'][k]!=v]==['src/bin/collect.rs']
def diagnose():
 import multiprocessing as mp
 records=[]
 for t in read(X/'protocol.json')['steps']:
  tag=t['tag'];path=Q/'runs'/tag
  if not read(path/'done.json')['failures']:continue
  for z in read(path/'data.gz'):
   if z['ok']:continue
   targets=[a['id']for a in z['duels']if not a['ok']]if 'duels'in z else [None]
   for ix in targets:records.append(dict(tag=tag,s=z['seed'],k=z['arm'],cfg=z['cfg'],ix=ix,origin=t.get('origin')))
 assert len(records)==7
 path=Q/'incidents'
 polab.prepare(path,'faultTrace',records)
 with ProcessPoolExecutor(1,initializer=polab.boot,initargs=(path,))as pool:
  facts=list(pool.map(one,records))
 put(path/'done.json',facts);put(X/'incidents.json',facts)
 print(now(),[(f['seed'],f['enc'],f['expected_terminal'],f['steps'])for f in facts])
def one(job):
 s=job['s'];arm=job['k'];cfg=dict(job['cfg'],watch=True)
 raw=Q/'runs'/job['tag']
 assert read(raw/'build.json')['binary']==polab.engine('p10')
 try:
  if job['ix']is None:polab.full(s,cfg)
  else:
   z=poeval.source(job['origin'],'L',s);q=poentry.encounter(z,job['ix'])
   poentry.battle(q,cfg)
 except RuntimeError:
  err=traceback.format_exc()
  assert polab.detach(err)
 else:raise AssertionError('failure did not reproduce')
 root=polab.base;f,=(root/'faults').glob(f'c-*-{s}-*.json')
 x=read(f)
 earlier=list((raw/'faults').glob(f'c-*-{s}-*.json'))
 if earlier:
  o=read(earlier[0])
  for k in ('tape','step','entry','actual','wanted','reached','ended','before'):assert o[k]==x[k]
 else:assert x['wanted']['terminal']and not x['ended']
 y=x['snapshots'];assert y[-1][0]+1==x['step']
 evidence=[]
 for step,b,i,u,queue,goal in y[-10:]:
  evidence.append(dict(step=step,turn=b['round'],action=u['action'],card=u['card'],hand=[a['kind']for a in b['hand']],
         top=[a['kind']for a in b['top']],queue=queue,
         hive=max([v for e in b['enemies']for k,v in e['powers']if k=='PersonalHive']+[0])))
 a=x['wanted'];b=x['reached']
 return dict(seed=s,tag=job['tag'],arm=arm,idx=job['ix'],enc=x['room'],steps=x['step'],expected_terminal=bool(a['terminal']),
    unchanged=bool(earlier),old=bind(earlier[0],raw)if earlier else None,new=bind(f,root),
    diff=sorted(k for k,v in a.items()if b.get(k)!=v)if b else ['no settlement'if a['terminal']else 'no C'],
    latest=evidence)
def run(which):
 check(0,1200)
 if which=='build':build()
 elif which=='probe':diagnose()
 else:raise ValueError(which)
