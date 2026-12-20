"""Physical assay cohorts. Each accepted label binds the collector, proof reader and second tape replay."""
from bv import *
import single,draw,public8 as pub
from concurrent.futures import ProcessPoolExecutor,as_completed
from collections import Counter
from functools import lru_cache
from multiprocessing.util import Finalize
import traceback,gc
@lru_cache(maxsize=12)
def parent(phase,seed):
    return load(U/phase/f'{seed}-L.gz')
def file(t):return U/'singles'/t['phase']/str(t['ix']//512)/(t['group']+'.gz')
def valid_source(t,x,root):
    z=root['fields']['trace']
    p=z['source']
    for k in p:
        if k not in ('boss','instances'):assert x[k]==p[k],k
    assert p['boss'] in (None,t['boss'])
    assert len(p['instances'])==len(p['deck'])
    assert (p['max'] if t['protocol']=='N' else p['hp'])==z['entry_hp']
    return dict(build=pub.fingerprint(p),resource=pub.resource(p),instances=sig(p['instances']),source=sig(p))
def incompatible(t,p):
    # A combat-generated active potion cannot be disabled by removing active belt items at entry.
    if t['protocol']=='N' and any(k=='PetrifiedToad' for k,_,_ in p['native_counters']):
        return 'N/PetrifiedToad'
def execute(t):
    p=file(t)
    if p.exists():
        rec=load(p)
        assert rec['task']==t
        return [p.relative_to(U).as_posix(),digest(p)]
    safe()
    cost=single.meter();wall=time.time()
    a=parent(t['phase'],t['seed'])
    base,states,requests,law=draw.bind(t,a)
    if incompatible(t,base):
        save(p,dict(task=t,law=law,rows=[],failure=dict(reason=incompatible(t,base)),attempted=0,
                    cpu=single.meter()-cost,times=[],wall=time.time()-wall))
        return [p.relative_to(U).as_posix(),digest(p)]
    results=[];failure=None;attempted=0
    entered=False;times=[]
    try:
        for j,group in enumerate(requests):
            row=[]
            for i,q in enumerate(group):
                entered=False;before=single.meter()
                root=single.enter(q)
                actual=valid_source(t,states[i],root)
                ready=single.meter()
                entered=True;attempted+=1
                z=single.fight(q,root)
                out=single.meter()
                times.append([ready-before,out-ready])
                row.append(dict(ref=sig(q),enemy=q['enc'],**actual,**z))
            results.append(row)
    except Exception:
        failure=dict(rep=j,index=i,trace=traceback.format_exc()[-1700:],entered=entered)
        if row:results.append(row)
    rec=dict(task=t,law=law,rows=results,failure=failure,attempted=attempted,
            cpu=single.meter()-cost,times=times,wall=time.time()-wall)
    save(p,rec)
    gc.collect(0)
    return [p.relative_to(U).as_posix(),digest(p)]
def start_reader():
    global tr,slot
    refs=single.binaries()
    work=U/'second-tape'/f'{os.getpid()}-{time.time_ns()}'
    work.mkdir(parents=True)
    slot=work/'request'
    slot.write_bytes(b'null')
    tr=subprocess.Popen([A/refs['retrace']['path']],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=dict(os.environ,CD2_SLOT=str(slot)))
    def close():
        tr.stdin.close();tr.stdout.close();tr.wait(timeout=20)
    Finalize(None,close,exitpriority=20)
def replay(ref):
    f,h=ref
    path=U/f
    assert digest(path)==h
    a=load(path)
    t=a['task']
    original=parent(t['phase'],t['seed'])
    original_state,states,requests,law=draw.bind(t,original)
    blocked=incompatible(t,original_state)
    assert sig(law)==sig(a['law'])
    if not a['failure']:assert len(a['rows'])==len(requests) and all(len(v)==len(states) for v in a['rows'])
    count=0;acc=Counter();checks=[]
    for j,group in enumerate(a['rows']):
        for i,z in enumerate(group):
            q=requests[j][i]
            assert z['ref']==sig(q) and z['proof']=='FULL' and z['enemy']==q['enc']
            assert z['net']==z['hp']-z['end'] and (z['end']>0)==bool(z['win'])
            for k in 'bc':
                n=z['counts'].get(k+'_submitted',0)
                assert n==z['counts'].get(k+'_passed',0)
                acc[k]+=n
            slot.write_bytes(orjson.dumps(q))
            tr.stdin.write(orjson.dumps(dict(seed=q['seed'],tape=z['tape']))+b'\n');tr.stdin.flush()
            x=orjson.loads(tr.stdout.readline())
            assert sig(x)==z['boundary'] and not x['open'] and x['count']==1
            b,=x['fights']
            assert b['entry']==z['opening'] and b['hp']==z['end'] and b['win']==z['win']
            assert b['potions']==z['spent'] and b['enc']==z['enemy']
            assert b['permanent']['deck']==states[i]['deck'] and z['build']==pub.fingerprint(states[i])
            assert z['resource']==pub.resource(states[i])
            assert z['hp']==states[i]['max' if t['protocol']=='N' else 'hp']
            if t['protocol']=='N' and z['spent']:blocked=blocked or 'N/generated_active'
            checks.append(z['boundary']);count+=1
    return dict(task=t['group'],digest=h,count=count,passed=not (a['failure'] or blocked),blocked=blocked,counts=acc,
                attempted=a['attempted'],cpu=a['cpu'],times=a['times'],replay=sig(checks))
def blocks(gen,rev,phase,plan,size=190):
    ts=plan['tasks']
    for j in range(0,len(ts),size):
        safe()
        p=U/'single-blocks'/phase/f"{plan['offset']:05d}-{j:05d}.gz"
        chunk=ts[j:j+size]
        if p.exists():
            assert load(p)['tasks']==sig(chunk)
            continue
        begin=time.time()
        jobs={gen.submit(execute,t):i for i,t in enumerate(chunk)}
        waits={};refs=[None]*len(chunk);proofs=[None]*len(chunk)
        for job in as_completed(jobs):
            ix=jobs[job]
            ref=refs[ix]=job.result()
            waits[rev.submit(replay,ref)]=ix
        finish=time.time()
        for job in as_completed(waits):proofs[waits[job]]=job.result()
        for t,r in zip(chunk,proofs):assert t['group']==r['task']
        z=dict(start=begin,gen=finish-begin,wall=time.time()-begin,tasks=sig(chunk),refs=refs,receipts=proofs)
        save(p,z)
        nok=sum(r['passed'] for r in proofs)
        print(phase,p.name,len(chunk),nok,sum(r['count'] for r in proofs),round(z['wall'],2),
              round(sum(r['cpu'] for r in proofs)/1e9,2),int(elapsed()),flush=True)
        if sum(not r['passed'] and not r.get('blocked') for r in proofs)>max(3,len(chunk)*.1):
            raise ValueError('check physical loader')
def batch(phase,plans,workers=8,readers=2,size=190):
    t=time.time()
    with ProcessPoolExecutor(workers,initializer=single.start) as gen,ProcessPoolExecutor(readers,initializer=start_reader) as rev:
        for plan in plans:blocks(gen,rev,phase,plan,size)
    print('done',phase,round(time.time()-t,2),flush=True)
def main(phase):
    assert phase=='probe'
    with mutex('active'):batch(phase,[load(draw.path_of(phase,0))],size=95)
if __name__=='__main__':run(main)
