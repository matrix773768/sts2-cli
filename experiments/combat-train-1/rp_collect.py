"""Acquire blinded P0 donors. Every resolved act 2 Hard entrance is eligible."""
from session import *
from rp_probe import engines,nv
from rp_trace import Trace,same
from multiprocessing.util import Finalize
from concurrent.futures import ProcessPoolExecutor
def runtime():
    p=R/'work'/f'{os.getpid()}-{time.time_ns()}'
    p.mkdir(parents=True)
    return p
def setup():
    global tr
    nv.p.torch.set_num_threads(1)
    nv.LAB=nv.AdaptLab(runtime(),*engines(),None)
    tr=Trace()
    Finalize(None,tr.close,exitpriority=30);Finalize(None,nv.LAB.close,exitpriority=20)
def prove(rec):
    d=rec['data'];w=d['world'];p=d['proof'];r=d['result']
    assert d['verified'] and d['verification']=='FULL' and not d['scoring']['adapted']
    assert p['actual'] and p['outside'] and not r['invalid'] and r['arm']=='B2-NBC'
    assert r['tape']==w['tape'] and d['seed']==w['world']
    for k in ('b','c'):
        counts=p['counts']
        assert counts.get(k+'_submitted',0)==counts.get(k+'_passed',0)
        assert len(r[k+'_receipts'])==counts.get(k+'_quotes',0)
    if d['status'] not in ('Death','Boss2Clear'):return [],False
    query=[nv.entry_record(w,q) for q in w['settled'] if q['room'] in TIERS and q['entry_step'] in
           {f['step'] for f in w['ov_fights'] if f['entry']['act']==2}]
    assert query==rec['entries']
    return [[j,u['room'],u['start'],u['encounter']] for j,u in enumerate(query)],True
def donor(item):
    phase,s=item
    guard(3500000000)
    path=R/phase/'donors'/f'{s}.json.gz'
    if not path.exists():
        t=time.perf_counter()
        rec=nv.acquisition(s,'source-natural')
        elig,ok=prove(rec);d=rec['data'];w=d['world']
        if ok:same(w,tr.run(s,w['tape']))
        put(path,dict(seed=s,record=rec,entries=elig,ok=ok,wall=time.perf_counter()-t))
    dat=obj(path);assert dat['seed']==s
    return [s,pin(path),dat['entries'],dat['ok']]
def main(phase,n,workers):
    guard(4000000000)
    assert phase in ('pilot','confirmation')
    if phase=='confirmation':
        q=read(LOCK);verify_code(q['code']);assert q['level']['donors']==n and q['registry']==pin(REG)
    seq=obj(REG)['roles'][phase][:n];assert len(seq)==n
    begin=time.perf_counter();found=[];counts=Counter()
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for i,r in enumerate(pool.map(donor,[(phase,s) for s in seq]),1):
            found.append(r)
            counts.update(set(z[1] for z in r[2]));counts['technical']+=not r[3]
            if i%32==0 or i in (1,n):print(phase,i,counts,round(time.perf_counter()-begin,2),free(),flush=True)
    elapsed=time.perf_counter()-begin
    print(put(R/phase/'parents.json.gz',dict(parents=found,source=pin(REG),time=elapsed,workers=workers,
                             eligible=counts,**{'completed':stamp()})),elapsed,flush=True)
if __name__=='__main__':main(sys.argv[1],*map(int,sys.argv[2:]))
