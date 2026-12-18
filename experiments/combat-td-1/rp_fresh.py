"""Forward-only stream, bounded in-flight windows. Unresolved assignments never replaced."""
from fastlane import *
from library import Writer,split
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
import fastlane as lane
import gc
PLAN=X/'design/fresh.json'
BATCH=16
def launchable():
    return power() and not (JOB/'stop.json').exists() and free()>107000000000 and (
        now()+timedelta(seconds=300)<CUTOFF and elapsed()<32100 and not (X/'drain.json').exists())
def run_one(s):
    try:return play(s)
    except Exception:
        err=traceback.format_exc();logs={}
        try:
            lane.LIVE.bridge.err.flush()
            logs['bridge']=(lane.LIVE.bridge.work/'stderr').read_text(errors='replace')[-8000:]
        except Exception:pass
        issue=put(X/'issues/fresh'/f'{s}.{time.time_ns()}.json.gz',dict(seed=s,error=err,logs=logs,engine=pin(PLAN)))
        # A dead bridge is discarded. This seed stays technically unresolved.
        p=lane.LIVE.bridge.proc
        if p is None or p.poll() is not None:
            lane.LIVE.close();lane.TR.close()
            setup()
        return None,issue,None
def batch(item):
    number,seeds=item
    gate(2500000000)
    at=time.perf_counter()
    dest=X/'shards/fresh'/str(number).zfill(5)
    if (dest/'ready.json').exists():
        ready=read(dest/'ready.json')
        assert ready['extra']['seeds']==seeds and ready['extra']['plan']==pin(PLAN)
        return pin(dest/'ready.json')
    wr=Writer();proofs=[];issues=[]
    for s in seeds:
        gate(2000000000)
        d,x,v=run_one(s)
        if d is None:
            issues.append([s,'failure',x]);continue
        if x is None:
            bad=put(X/'issues/fresh'/f'{s}.{time.time_ns()}.json.gz',d)
            issues.append([s,d['status'],bad]);continue
        assert v['seed']==s and v['verification']=='FULL'
        slot=len(proofs);proofs.append(v)
        for f in x['fights']:wr.add(s,'Legacy-A2',split(s),f,slot)
        del d,x,v
    gc.collect()
    bundle=put(dest/(str(time.time_ns())+'.evidence.gz'),proofs)
    # Publish nothing trainable before independent readback.
    check=obj(open_pin(bundle))
    assert check==orjson.loads(packed(proofs))
    wr.parent=[[v['seed'],i,digest(v['tape'])] for i,v in enumerate(check)]
    assert len(wr.parent)+len(issues)==len(seeds)
    extra=dict(plan=pin(PLAN),seeds=seeds,bundle=bundle,issues=issues,seconds=time.perf_counter()-at,
               cpu_ns=sum(v['worker_ns'] for v in proofs),proof_s=sum(sum(v['times'].values()) for v in proofs),
               B=sum(v['counts']['b_passed'] for v in proofs),C=sum(v['counts']['c_passed'] for v in proofs))
    r=wr.save(dest,'fresh',extra)
    assert len(issues)<=3,(number,issues)
    return r
def run(start,end,workers):
    gate(3000000000)
    seeds=obj(REG)['roles']['fresh']
    assert 0<=start<end<=len(seeds) and start%BATCH==end%BATCH==0
    pilot=read(X/'engineering/tp8.json');assert pilot['environment']==ENV
    if not PLAN.exists():
        put(PLAN,dict(at=now().isoformat(),reg=pin(REG),contract=pin(JOB/'amendment.json'),policy=sha(POLICY),
            pilot=pin(X/'engineering/tp8.json'),engines=read(X/'design/os1.json')['engine'],environment=ENV,
            execution='Legacy-A2, original TP8 O96, FULL actual, all inner proofs plus independent reader. P0 only',
            eligibility='allocated prefix. include real deaths and recoveries. all technical unresolved separate, no redraw.',
            width=BATCH,rule='end of wall clock or safe disk dispatch; at most one in-flight batch per worker'))
    assert read(PLAN)['reg']==pin(REG)
    todo=iter([(i//BATCH,seeds[i:i+BATCH]) for i in range(start,end,BATCH)])
    at=time.perf_counter();c=Counter();refs={};bad=0
    with ProcessPoolExecutor(workers,initializer=setup) as pool:
        active={}
        while True:
            while len(active)<workers and launchable():
                task=next(todo,None)
                if task is None:break
                active[pool.submit(batch,task)]=task[0]
            if not active:break
            for z in wait(active,return_when=FIRST_COMPLETED).done:
                i=active.pop(z);ref=refs[i]=z.result()
                info=read(open_pin(ref));c.update(info['counts']);bad+=len(info['extra']['issues'])
                assert bad<max(10,len(refs)*BATCH*.03)
                if len(refs)%16==0 or len(refs)==1:
                    print('done',start,len(refs)*BATCH,bad,dict(c),round(time.perf_counter()-at,2),free(),flush=True)
    assert sorted(refs)==list(range(start//BATCH,start//BATCH+len(refs)))
    result=dict(start=start,stop=start+len(refs)*BATCH,demand=end,parts=[refs[k] for k in sorted(refs)],
                c=c,issues=bad,closed=now().isoformat(),seconds=time.perf_counter()-at)
    print(put(X/'ledger'/f'fresh-{start}-{time.time_ns()}.json',result),result['stop'],flush=True)
if __name__=='__main__':run(*map(int,sys.argv[1:]))
