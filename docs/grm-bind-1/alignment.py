"""Complete the rectangular development transport for first-example checks only.
No regular dose, first demonstration, historic, transfer or final model changes."""
from learn import *
from workload import *
def augment():
 plan=codecheck('plan')
 code=freeze_id()
 current=sorted(p.name for p in (D/'submit').iterdir())
 assert current==sorted(jobkey(spec)+'.gz' for spec in list(workloads(True))[:4])
 assert not (D/'pred/symbol').exists()and not (X/'reveal.json').exists()
 needed={key(l,n)for l,L in grids().items()for n in L}
 usable={(int(r['seed']),key(r['level'],r['n']))for r in readtab('first')}
 data=[packed(lesson(l))for l in range(6)]
 ref={};ledger=[];t0=time.perf_counter()
 for j,(seed,ix)in enumerate(permutations(plan)):
  fit=readfit(seed);idx={};models={}
  freq=Counter()
  for l in range(6):
   z=[data[l][k]for k in ix[l]];last=0
   for n in sorted(grids().get(l,set())|{TRAIN[l]}):
    name=key(l,n)
    for s,c,r in z[last:n]:freq[s,c]+=1
    last=n
    if name in fit['index']:
     x=fit['index'][name]['prefix']
     assert raw(x)==raw([[s,c,v]for (s,c),v in freq.items()])
     continue
    assert name in needed and (seed,name)not in usable and n not in DOSES and n<TRAIN[l]
    s0={'prefix':[[s,c,v]for (s,c),v in freq.items()],'ids':{},'standard':False}
    for m in SYM:
     start=time.perf_counter()
     a=state(build(freq,m),m)
     dt=time.perf_counter()-start
     b=raw(a);h=sha(b)
     assert raw(state(restore(json.loads(b),m),m))==b
     models[h]=a;s0['ids'][m]=h
     ledger.append(dict(arm=m,seed=seed,topic=l,dose=n,model=h,roots=sum(freq.values()),labels=sum(len(c)*v for (s,c),v in freq.items()),bytes=len(b),seconds=dt))
    idx[name]=s0
  assert set(idx)==needed-set(fit['index'])
  ref[str(seed)]=put(D/'extra'/f'{seed}.gz',dict(index=idx,models=models))
  progress('alignment',j+1,7,time.perf_counter()-t0,'alignment.py')
 signed('alignment',dict(at=now(),origin=code,files=filegroup('alignment.py dispatch.py'),extra=ref,ledger=table('alignment',ledger),count=len(ledger),original=current,
  reason='The locked first-example workload unions seed-specific doses. Only initially absent, never reported rectangular development cells were materialized. No predictions scored or used in this decision.'))
 print('alignment receipt',len(ledger))
def allfit(seed):
 auth=codecheck('alignment');assert auth['origin']==fh(X/'freeze.json')
 a=readfit(seed);p=D/'extra'/f'{seed}.gz'
 assert fh(p)==auth['extra'][str(seed)]
 b=unpack(p)
 assert not set(a['index']).intersection(b['index'])
 for h in a['models'].keys()&b['models'].keys():assert a['models'][h]==b['models'][h]
 for k in ('index','models'):a[k].update(b[k])
 return a
if __name__=='__main__':
 with job('alignment'):augment()
