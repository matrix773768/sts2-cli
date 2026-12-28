"""Bound speculative production by a lower bound on the number of worlds still needed."""
from engines import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
def necessary(b):
    return max(sum(64-b.filled[e]for e,(room,_)in STRATA.items()if room=='Boss'),
               max(64-b.filled[e]for e,(room,_)in STRATA.items()if room=='Elite'))
def afterpilot():
    native.guard(True)
    ac,base,g,h=setup();plan,pin=verified(base,g)
    first=get('pilot.json');codes(first['pins'])
    assert first['registry']==pin and first['pieces']==[digest(native.donor_file(i))for i in range(8)]
    return ac,g,h,plan,pin
def collect(n):
    ac,g,h,plan,pin=afterpilot()
    assert 1<=n<=8 and not native.LOCK.exists()
    b=resume(plan,pin,g,h)
    assert b.cursor>=8
    writeout('batches/'+str(time.time_ns())+'.json',dict(start=b.cursor,processes=n,at=now(),code=codepins(),registry=pin))
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'),initializer=init_worker)as workers:
        while b.cursor<len(plan)and not b.full():
            guard()
            # At most one boss, at most one eligible copy per elite encounter in any world.
            stop=b.cursor+min(n*4,necessary(b))
            group=plan[b.cursor:stop]
            print('start',b.cursor,'batch',len(group),'elapsed',round(time.monotonic()-start),flush=True)
            try:
                for z,data in zip(group,workers.map(produce,((v,pin) for v in group)),strict=True):
                    push(z,pin,g,h,b,data)
            except Exception:
                record_failure('collection',b.cursor)
                raise
    print('end',b.cursor,len(b.take),b.filled,b.cuts,flush=True)
def freeze():
    ac,g,h,plan,pin=afterpilot()
    assert not list((OUT/'reference').glob('*.gz'))and not native.LOCK.exists()
    b=resume(plan,pin,g,h)
    assert b.full() or b.cursor==len(plan)
    if min(b.filled.values())<8:
        writeout('shortfall.json',dict(at=now(),available=b.filled,missing={e:64-b.filled[e]for e in STRATA}));return
    m=native.gather(plan,pin,g,h)
    assert dict(b.lock(),registry=pin,donor_files=m['donor_files'])==m
    native.audit_index(m,plan,pin,g,h)
    assert len(m['donor_files'])==b.cursor
    writeout('manifest.json',m)
    pin_m=digest(native.LOCK)
    used={r['index']for r in m['rows']}
    assignments=['held'if i>=b.cursor else 'panel'if i in used else 'scanned'for i in range(len(plan))]
    write(OUT.parent/'disposition.json',dict(assignments=assignments,manifest=pin_m,registry=pin,purpose='evaluation only, all identities excluded from reuse'))
    writeout('freeze.json',dict(at=now(),code=codepins(),manifest=pin_m,registry=pin,count=len(m['rows']),
                 disposition=digest(OUT.parent/'disposition.json'),reserved=digest(OUT.parent/'reserved.json')))
    print('LOCKED',pin_m,len(m['rows']),Counter(assignments),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='collect':collect(int(sys.argv[2]))
    elif sys.argv[1]=='freeze':freeze()
    else:raise ValueError()
