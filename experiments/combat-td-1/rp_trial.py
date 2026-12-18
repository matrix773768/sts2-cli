"""Production comparison only. No training/development or unexposed confirmation sources."""
from paired import *
from concurrent.futures import ProcessPoolExecutor
import gc
def triple(task):
    i,items=task
    gate(2000000000)
    dest=X/'shards/pairtrials'/f'{i:03}'
    if (dest/'ready.json').exists():return pin(dest/'ready.json')
    wr=Writer();failed=[];at=time.perf_counter()
    for item in items:
        s=item['seed']
        q=obj(open_pin(item['parent']))
        r=q['entries'][item['j']]
        assert r['start']==item['start'] and s==r['seed'] and item['room']==r['room']
        answers={};projections={};tick=time.perf_counter()
        try:
            for name in sorted(ARMS,key=lambda k:digest(['order',s,item['start'],k])):
                answers[name],projections[name]=isolated(r,name)
            assert all(a['world']['audit_root_public']==answers['P0']['world']['audit_root_public'] for a in answers.values())
            assert all(f['permanent']==projections['P0']['permanent'] for f in projections.values())
            source=next(f for f in q['data']['world']['settled'] if f['entry_step']==item['start'])
            assert source['cs']==[v[:2] for v in projections['P0']['cs']]
        except Exception:
            failed.append(put(dest/f'{s}-{time.time_ns()}.failed.gz',dict(item=item,err=traceback.format_exc(),arms=answers)))
            continue
        ref=put(dest/f'{s}-{time.time_ns()}.triple.gz',dict(item=item,answers=answers,seconds=time.perf_counter()-tick))
        receipt=len(wr.parent);wr.parent.append(ref)
        # The P0 parent is the existing source. Its identity replay earns no new training rows.
        for name in ARMS[1:]:wr.add(s,'Legacy-A2/P0-entry',split(s),projections[name],receipt,name)
    gc.collect()
    return wr.save(dest,'pairtrials',dict(lock=pin(SELECTION),failed=failed,elapsed=time.perf_counter()-at))
def label_c(item):
    gate(2000000000)
    s=item['seed'];dest=HOME/'labels'/f'{s}.json.gz'
    if dest.exists():return pin(dest)
    q=obj(open_pin(item['parent']));r=slate(q['roots'][item['j']])
    assert item['slate']==digest(r)
    physical(r,q['data']['world'])
    tick=time.perf_counter()
    try:
        data=common(r,item['keys'])
        assert len(data['observations'])==8
        assert sum(o['proof']['full'] for o in data['observations'])==8*len(ARMS)*len(r['candidates'])
        return put(dest,dict(ok=True,root=r,allocation=item,lock=pin(SELECTION),data=data,seconds=time.perf_counter()-tick))
    except Exception:
        return put(dest,dict(ok=False,root=r,allocation=item,error=traceback.format_exc(),seconds=time.perf_counter()-tick))
def run(workers):
    selection=obj(SELECTION)
    assert selection['allocation']==pin(HOME/'design.json')
    design=read(HOME/'design.json')
    assert pin(COLD)==design['cold'] and design['implementation']==sha(HERE/'paired.py')
    starts=selection['entries'];roots=selection['roots']
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        for kind,fn,work in [('triple',triple,[(j//8,starts[j:j+8]) for j in range(0,len(starts),8)]),
                             ('common',label_c,roots)]:
            final=HOME/(kind+'.json')
            if final.exists():continue
            at=time.perf_counter();refs=[];bad=0;success=0
            for i,r in enumerate(pool.map(fn,work),1):
                refs.append(r)
                v=obj(open_pin(r))
                if kind=='triple':bad+=len(v['extra']['failed']);success+=v['counts'].get('physical',0)//2
                else:bad+=int(not v['ok']);success+=int(v['ok'])
                if i==1 or i%4==0:print(kind,i,success,bad,round(time.perf_counter()-at,2),free(),flush=True)
                assert bad<=max(3,(bad+success)*.1)
            put(final,dict(assignment=pin(SELECTION),refs=refs,failed=bad,passed=success))
if __name__=='__main__':run(int(sys.argv[1]))
