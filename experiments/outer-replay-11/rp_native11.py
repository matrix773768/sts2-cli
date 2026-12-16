"""Parallel native production. A complete question-fold is visible only after its last proof."""
from rp_roots11 import *
from rp_batch8 import process,paths,config8,find
from rp_audit8 import verify_one
from concurrent.futures import wait,FIRST_COMPLETED
from collections import deque
from datetime import datetime
import os,sys,time

def init_check():
    gc.disable()
def phasefile(g):
    return JOB/'batches'/g/'done.json.gz'
def identity(t):
    return (t['root'],t['enemy'],3 if t['depth']==3 else 2)
def grouped(tasks):
    targets=defaultdict(list)
    for t in tasks:targets[identity(t)].append(t)
    return targets
def finalpath(g,q):
    return JOB/'audit'/g/(sig(q)+'.json.gz')

def guard(role):
    lock=fast(lockfile(role))
    assert open_pin(lock['inputs'])==paper(role) and open_pin(lock['prior'])==JOB/'previous.json'
    if role=='held':assert open_pin(lock['allocation'])==PLAN
    assert read(JOB/ST8/'backend.json')==read(EIGHTH/ST8/'backend.json')
    assert sha(POLICY)==fast(PR/'config.json')['policy']
    for path in ['collector','proof3']:open_pin(read(JOB/ST8/'backend.json')[path])
    for k,h in lock['prediction']['fingerprints'].items():assert h==sha(PR/f'weights-{k}.npz')
    panel=fast(paper(role))
    for u in panel['db'].values():
        assert u==find(u['id']) and u['role']==role
    if role=='held':
        rules=read(PLAN)
        assert rules['rules']==lock['settings']
        for filename,h in rules['scripts'].items():assert sha(HERE/filename)==h
    assert now()>datetime.fromisoformat(lock['time'])
    return lock
def produce(g,tasks,locked,pool,audit,n):
    destination=phasefile(g)
    if destination.exists():
        old=fast(destination)
        assert old['lock']==locked and old['plan']==sig(tasks)
        return True
    clock=time.time()
    shards=grouped(tasks);complete={}
    plan={sig(t):t for t in tasks}
    assert len(plan)==len(tasks)
    seen={};queue=deque();c=Counter()
    for q,b in shards.items():
        f=finalpath(g,q)
        if f.exists():
            old=fast(f)
            assert old['lock']==locked and old['plan']==sig(b)
            complete[q]=pin(f)
        else:
            for t in b:
                _,r,x=paths(t)
                if r.exists() or x.exists():
                    assert r.exists()!=x.exists()
                    seen[sig(t)]=pin(r if r.exists() else x)
                queue.append(t)
    planned=sum(len(t['moves'])*t['n'] for t in tasks)
    start=dict(at=clock,plan=sig(tasks),lock=locked,scheduled=planned,shards=len(tasks),questions=len(shards),
        existing=len(seen),archived=len(complete))
    print('begin',g,start['questions'],planned,'resume',len(seen),len(complete),now(),flush=True)
    inflight={};checking={};checked={};refs={}
    next_log=1000
    def verify(k,f):
        assert k not in refs
        refs[k]=f
        checking[audit.submit(verify_one,f)]=k
    while queue or inflight or checking:
        while queue and len(inflight)<2*n and len(checking)<24 and now()<CUTOFF:
            gate(450000000)
            t=queue.popleft()
            k=sig(t)
            if k in seen:verify(k,seen[k])
            else:inflight[pool.submit(process,t)]=k
        if not (inflight or checking):break
        done,_=wait([*inflight,*checking],timeout=9,return_when=FIRST_COMPLETED)
        for fut in done:
            if fut in inflight:
                k=inflight.pop(fut)
                verify(k,fut.result())
                continue
            k=checking.pop(fut)
            proof=fut.result()
            assert proof['task']==k
            checked[k]=proof
            t=plan[k];q=identity(t);group=shards[q]
            ids=[sig(v) for v in group]
            if all(i in checked for i in ids):
                total=Counter()
                for i in ids:total.update(checked[i].get('counts',{}))
                ok=all('partial' not in checked[i] for i in ids)
                if ok:assert total['battles']==sum(len(v['moves'])*v['n'] for v in group)
                c.update(total)
                pub=dict(lock=locked,plan=sig(group),key=q,ok=ok,total=total,rows=[checked[i] for i in ids],
                         refs=[refs[i] for i in ids])
                complete[q]=put5(finalpath(g,q),pub)
                if not ok:print('isolated',q,flush=True)
            c['processed']+=len(t['moves'])*t['n']
            if c['processed']>=next_log:
                print(g,c['processed'],planned,'proof groups',len(complete),'elapsed',round(time.time()-clock,1),flush=True)
                next_log+=2000
    end=time.time()
    record=dict(**start,finished=end,processed=c['processed'],complete=len(complete)==len(shards),
                refs=[complete[q] for q in shards if q in complete])
    print('end',g,len(complete),planned,round(end-clock,2),round(c['processed']/(end-clock),2),now(),flush=True)
    if record['complete']:
        put5(destination,record)
        return True
    put5(destination.with_name('interrupted-'+str(time.time_ns())+'.json.gz'),record)
    return False

def collect10(role,n):
    assert role in ('pilot','held')
    gate(600000000)
    lock=guard(role)
    locked=pin(lockfile(role))
    phases=['PN'] if role=='pilot' else ['A','B']
    tasks=lock['tasks']
    assert set(tasks)<=set(phases)
    with ProcessPoolExecutor(n) as pool,ProcessPoolExecutor(2,initializer=init_check) as readers:
        for g in phases:
            if not tasks.get(g):continue
            if not produce(g,tasks[g],locked,pool,readers,n):return
        if role=='pilot':
            t=tasks['PN'][0];start=time.perf_counter()
            existing=process(t)
            assert existing==pin(paths(t)[1])
            assert verify_one(existing)['task']==sig(t)
            print('receipt recovery seconds',time.perf_counter()-start,flush=True)
    print('workers drained',role,flush=True)

if __name__=='__main__':collect10(sys.argv[1],int(sys.argv[2]))
