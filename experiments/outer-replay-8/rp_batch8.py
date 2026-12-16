"""Account for every attempt. Publish a receipt only after a full cross-action comparison."""
from rp_panel8 import *
import concurrent.futures
import contextlib

DATA=JOB/'samples'
PH=JOB/'batches'
PASS=DES/'gate.json'
TEST=DES/'blind.json.gz'
LOCK=DES/'choices.json.gz'

def paths(t):
    f=DATA/t['g']/str(t['seed'])/(sig(t)[:24]+'.json.gz')
    return f,f.with_suffix('.receipt'),f.with_suffix('.missing')

@lru_cache(1)
def backend():
    return sha(JOB/ST8/'backend.json'),sha(POLICY)

def config8(u,t):
    back,strategy=backend()
    return dict(task=t,input=sig(u),hardware=back,policy=strategy,H=HIGH,N=PROTOCOL,
                constructs=[sig(endpoint(u,x)) for x in t['moves']])

def process(t):
    # The hot path primarily builds acyclic native JSON trees. Collect residual cycles
    # between groups, never in the middle of an action or proof exchange.
    import gc
    gc.disable()
    process.visited=getattr(process,'visited',0)+1
    if process.visited%64==0:
        gc.collect()
    u=find(t['id'])
    gate(1500000000)
    dest,rec,fail=paths(t)
    cfg=config8(u,t)
    if fail.exists() or rec.exists():
        assert fail.exists()!=rec.exists()
        r=fail if fail.exists() else rec
        return pin(r)
    if dest.exists():
        pairs=fast(dest)
        assert pairs['cfg']==cfg
        records=pairs['records']
    else:
        records=[]
        try:
            for j,k,h in itertools.product(range(len(t['moves'])),range(t['n']),t['arms']):
                check()
                records.append(play8(u,t,j,k,h))
        except Exception:
            msg=traceback.format_exc()
            current=BANK.get(ST8)
            if current is not None:
                err=current.bridge.work/'stderr'
                if err.exists():
                    msg+='\nfull collector stderr:\n'+err.read_text(errors='replace')
            f=dest.parent/f'partial-{time.time_ns()}.json.gz'
            ref=put5(f,dict(cfg=cfg,partial=records,error=msg))
            print('exception',t['id'],t['enemy'],len(records),msg[-500:],flush=True)
            lab=BANK.pop(ST8,None)
            if lab:
                with contextlib.suppress(Exception):
                    lab.close()
            if 'assertion failed: ended' in msg:
                reason='native ended'
            elif 'C-end step=' in msg and 'assertion `left == right` failed' in msg:
                reason='native C-end board disagreement'
            else:
                raise
            return put5(fail,dict(cfg=sig(cfg),reason=reason,partial=ref,n=len(records)))
        put5(dest,dict(cfg=cfg,records=records))
    assert len(records)==len(t['moves'])*t['n']*len(t['arms'])
    comparisons=[compare(n,h) for n,h in zip(records[::2],records[1::2],strict=True)] if t['arms']=='NH' else []
    return put5(rec,dict(config=sig(cfg),payload=pin(dest),t=t,rows=[compact(u,t,r) for r in records],pairs=comparisons))

def gettasks(name):
    all_tasks=plan8(name)
    if donefile(name).exists():
        d=fast(donefile(name))
        if 'prefix' in d:
            assert d['unreduced']==sig(all_tasks)
            return all_tasks[:d['prefix']]
    return all_tasks
def plan8(name):
    if name in ('targetA','targetB','pilotA','pilotB','train','dev'):
        if name=='train':
            assert fast(PASS)['expand']
        return fast(PACK)['units'][name]
    assert fast(LOCK)['blind']==pin(TEST)
    if name=='pair_more':
        d=fast(DES/'pairs32.json.gz')
        assert d['selection']==pin(LOCK)
        return d['tasks']
    if name=='cal_ext':
        d=fast(DES/'extend.json.gz')
        assert d['lock']==pin(LOCK)
        return d['tasks']
    if name=='retest':
        return fast(DES/'retest.json.gz')['tasks']
    return fast(TEST)['units'][name]

def donefile(name):
    return PH/name/'done.json.gz'

def run_phase(name,ex,n,until):
    gate(2000000000)
    assert len(read(ENG/'accepted.json')['rows'])==24
    tasks=gettasks(name)
    assert len(tasks)==len(set(sig(t) for t in tasks))>0
    f=donefile(name)
    if f.exists():
        assert fast(f)['plan']==sig(tasks)
        return True
    clock=time.time()
    pending={}
    refs={}
    jobs=[]
    for t in tasks:
        raw,rec,lost=paths(t)
        if not (rec.exists() or lost.exists()):
            jobs.append(t)
        else:
            refs[sig(t)]=pin(rec if rec.exists() else lost)
    def num(t):
        return len(t['arms'])*len(t['moves'])*t['n']
    print(name,'remaining',len(jobs),'battles',sum(map(num,jobs)),now().isoformat(),flush=True)
    count=i=0
    while pending or i<len(jobs):
        while i<len(jobs) and len(pending)<n*2 and now()<until:
            gate(1500000000)
            t=jobs[i]
            pending[ex.submit(process,t)]=t
            i+=1
        if not pending:
            break
        completed,_=concurrent.futures.wait(pending,timeout=10,return_when=concurrent.futures.FIRST_COMPLETED)
        for v in completed:
            t=pending.pop(v)
            refs[sig(t)]=v.result()
            count+=num(t)
            if len(refs)<=2 or len(refs)%25==0:
                print(name,len(refs),len(tasks),count,round(time.time()-clock,2),flush=True)
    complete=len(refs)==len(tasks)
    record=dict(at=clock,finish=time.time(),n=count,refs=refs,plan=sig(tasks),complete=complete,
                panel=pin(PACK) if name in ('train','pilotA','pilotB','targetA','targetB') else pin(LOCK))
    print('end',name,len(refs),count,round(time.time()-clock,2),flush=True)
    if not complete and refs and name in ('train','repeat','cal','pair_train','pair_held','late','retest','cal_ext','pair_more'):
        # Time-based dose. All submitted jobs finish, never rank the results or select fast jobs.
        prefix=tasks[:len(refs)]
        assert set(refs)==set(map(sig,prefix))
        record.update(unreduced=sig(tasks),prefix=len(prefix),plan=sig(prefix),
            complete=True,until=until.isoformat(),available=len(tasks))
        put5(f,record)
    else:
        put5(f if complete else f.with_name(f'partial-{time.time_ns()}.json.gz'),record)
    return complete

if __name__=='__main__':
    n=int(sys.argv[1])
    limit=min(CUTOFF,START+timedelta(minutes=int(sys.argv[2])))
    with ProcessPoolExecutor(n) as ex:
        for name in sys.argv[3:]:
            if not run_phase(name,ex,n,limit):
                break
