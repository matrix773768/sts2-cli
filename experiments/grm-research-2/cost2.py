"""Reconcile accepted physical work globally. Include successful retries, never charge an alias twice."""
from base2 import *
def counts():
 import audit2
 guard();tabulations=[];unresolved=[];seen=set();orig=set()
 groups=sorted((U/'accepted').iterdir())
 f=lock('confirm');assert (X/'audit-confirm.json').is_file()
 sq=0;prior=set();alloc=set(ids('final')[:f['n']]);assert len(alloc)==f['n']
 for root in groups:
  k=root.name;z=Counter();seeds=set()
  for x in sorted(root.glob('*.gz')):
   b=read(x)
   for r,y in zip(b['refs'],b['reads'],strict=True):
    s,arm,file,h,size,seconds,cpu,extra=r
    assert y['hash']==h and y['path']==file and y['seed']==s
    seeds.add(s);z['entries']+=1
    if file.startswith('training/'):
     prior.add(s);z['history']+=1;continue
    if k=='confirm':assert s in alloc
    else:orig.add(s)
    if y.get('alias'):
     assert file in seen;z['alias']+=1;continue
    assert file not in seen;seen.add(file)
    if k=='parity':
     m,c,a,ed=audit2.inspect_path(r);assert not ed and m==y['metrics']
    if y['status']in ('ActionLimit','NativeFailure'):
     unresolved.append(dict(task=k,seed=s,arm=arm,status=y['status'],proof=y['verification'],file=file,hash=h))
    if y['status']=='NativeFailure':
     assert y['verification']=='unresolved'and not y['battles']
     z['technical']+=1;continue
    assert y['verification']in ['FULL','FULL-prefix']and y['metrics']['clear2']in [0,1,'?']
    for l in 'bc':
     w=y['counts'];assert w.get(l+'_submitted',0)==w.get(l+'_passed',0)
     z[l+'_passed']+=w.get(l+'_passed',0)
    z['games']+=1;z['fights']+=y['battles'];z['cpu']+=cpu;z['reader']+=y['reader_cpu'];z['outside']+=extra
    z['bytes']+=size;z[y['status']]+=1
  cert=X/('audit-'+k+'.json')
  if cert.exists():
   receipts=read(cert)['cost']
   for v,w in [('fights','full_fights'),('games','reader_files'),('cpu','cpu_ns'),('b_passed','binner'),('c_passed','cinner')]:
    if v=='games'and z['history']:continue
    assert z[v]==receipts.get(w,0),(k,v,z[v],receipts.get(w))
  if k=='confirm':assert seeds==alloc and z['entries']==len(alloc)*2
  tabulations.append(dict(task=k,worlds=len(seeds),**z))
 assert alloc.isdisjoint(orig|prior)
 actual={rel(p)for k in ['race','parity']for p in (U/k).rglob('*.gz')}|{rel(p)for p in (U/'technical').rglob('*.json')}
 assert seen==actual,(len(seen),len(actual),list(actual-seen)[:3])
 tab('cost',tabulations);tab('unresolved',unresolved)
 clock=log('jobs');p=log('progress');samples=[x.get('start',x.get('end'))for x in clock]+[x['status']for x in p]
 total=Counter()
 for row in tabulations:total.update({k:v for k,v in row.items()if k not in ('task','worlds')})
 z=dict(start=CLOCK['t0'],at=now(),seconds=elapsed(),free_low=min(v['free']for v in samples),free_start=lock('streams')['resources']['free'],ram_low=min(v['ram']for v in samples),ac=min(x['ac']for x in samples),head=HEAD,
  new_files=len(seen),worlds=len(orig|alloc),prior_unique=len(prior),totals=total,log_failures=[x['job']for x in clock if x.get('error')],deadline=CLOCK['end'])
 assert z['ac']==1 and z['free_low']>100.e9
 put(X/'cost.json',z);print(z)
if __name__=='__main__':
 with job():counts()
