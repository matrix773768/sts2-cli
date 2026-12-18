"""Generate all independent candidate-production parents with the frozen official strategy."""
from night import *
from library import Writer,Shard,split,digest
from rp_probe import setup,nv,engines
import rp_probe
from rp_trace import same
from concurrent.futures import ProcessPoolExecutor
import traceback,gc
REG=X/'design/partition.json.gz'
HOME=X/'paired'
def check_full(d):
    assert d['verified'] and d['verification']=='FULL' and not d['scoring']['adapted']
    p=d['proof'];r=d['result'];w=d['world']
    assert p['actual'] and p['outside'] and not r['invalid'] and r['arm']=='B2-NBC'
    assert r['tape']==w['tape'] and d['seed']==w['world']
    for k in ('b','c'):
        v=p['counts']
        assert v.get(k+'_submitted',0)==v[k+'_passed']
        assert len(r[k+'_receipts'])==v.get(k+'_quotes',0)
def acquire(s):
    dest=HOME/'worlds'/f'{s}.json.gz'
    if dest.exists():return pin(dest)
    try:
        q=nv.acquisition(s,'source-same-root')
        check_full(q['data'])
    except Exception:
        report=traceback.format_exc()
        return put(dest,dict(seed=s,problem=report,evidence=locals().get('q')))
    return put(dest,q)
def process(task):
    i,seeds=task
    gate(2300000000)
    dest=X/'shards/paired'/str(i).zfill(4)
    if (dest/'ready.json').exists():return pin(dest/'ready.json')
    writer=Writer();at=time.perf_counter();issues=[];eligible=[]
    for s in seeds:
        gate(2100000000)
        ref=acquire(s);p=len(writer.parent);writer.parent.append(ref)
        rec=obj(open_pin(ref))
        if 'problem' in rec:
            issues.append([s,'failure']);continue
        d=rec['data'];w=d['world']
        if d['status'] not in ('Death','Boss2Clear'):
            issues.append([s,d['status']]);continue
        x=rp_probe.TR.run(s,w['tape']);same(w,x)
        for f in x['fights']:writer.add(s,'Legacy-A2',split(s),f,p)
        eligible.extend([s,j,r['room'],r['start'],r['encounter']] for j,r in enumerate(rec['entries']))
        del rec,d,w,x
    gc.collect()
    assert len(issues)<len(seeds) or len(seeds)<4,issues
    return writer.save(dest,'paired',dict(issues=issues,eligible=eligible,duration=time.perf_counter()-at,seeds=seeds))
def run(n,workers):
    at=time.perf_counter();seeds=obj(REG)['roles']['paired']
    assert len(seeds)==1024 and n%8==0 and n<=len(seeds)
    if not (HOME/'plan.json').exists():
        put(HOME/'plan.json',dict(at=now().isoformat(),source=pin(REG),policy=sha(POLICY),engines=list(map(pin,engines())),
            maximum=512,sizes=[512,256,128],key='sha256([DATA1-pair,room,seed]) then minimum hash start within ancestor, unique per room',
            C='hash among recoverable deployed endpoints, at most one per ancestor; common keys, two policies plus Old',
            purpose='production; no formal confirmation; no win/loss or score filter'))
    refs=[];c=Counter()
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for i,r in enumerate(pool.map(process,[(k//8,seeds[k:k+8]) for k in range(0,n,8)]),1):
            v=read(open_pin(r));refs.append(r);c.update(v['counts'])
            if i%4==0 or i==1:print(i,c,round(time.perf_counter()-at,2),free(),flush=True)
    put(HOME/f'sources-{n}.json',dict(parts=refs,c=c,plan=pin(HOME/'plan.json')))
if __name__=='__main__':run(*map(int,sys.argv[1:]))
