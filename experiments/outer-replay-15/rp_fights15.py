"""Interleaved bounded publication. FULL and separate raw proof reconstruction in reader processes."""
from lab15 import *
from rp_native12 import initializer,native,audit,wait,FIRST_COMPLETED,ProcessPoolExecutor,Counter
from queue15 import pilot,files,done
import check15,gc

def examine(t,f):
    a=time.perf_counter()
    v=audit.verify_one(f)
    b=time.perf_counter()
    obs=check15.read_one((f,t,v))
    if 'partial' not in v:assert v['counts']['battles']==len(t['moves'])*4
    return dict(ref=f,audit=v,obs=obs,full_s=b-a,read_s=time.perf_counter()-b)
def transaction(t):
    a=time.perf_counter()
    failures=[]
    for i in range(3):
        try:
            f=native.process(t)
        except Exception as exc:
            if i==2:raise
            failures.append(dict(exception=str(exc)[:256]))
            continue
        if f['path'].endswith('.missing') and i<2:
            # Isolate a failed receipt without changing any byte of its raw attempt.
            path=open_pin(f)
            dest=path.with_name(str(time.time_ns())+'.missing')
            path.rename(dest)
            failures.append(pin(dest))
            continue
        return f,failures,time.perf_counter()-a
def launch(g,n):
    if g=='pilot':pilot()
    if done(g).exists():return
    cfg=fast(files(g))
    for ref in cfg['anchors']:open_pin(ref)
    assert cfg['partition']==sha(PLAN) and cfg['policy']==sha(POLICY) and cfg['hardware']==sha(JOB/'stage8b/backend.json')
    for k in ['collector','proof3']:open_pin(read(JOB/'stage8b/backend.json')[k])
    if g=='confirm':
        for k,h in read(RULE)['scripts'].items():assert sha(HERE/k)==h,k
        assert cfg['planned']==read(DOSE)['battles'] and read(DOSE)['rules']==sha(RULE)
    tasks=cfg['tasks']
    clock=time.perf_counter()
    before=measure({})[1]['allocated']
    issued=0;pending={};checking={};summary={};meta={};c=Counter();first=None
    threshold=100 if g=='pilot' else 500
    progress=0
    print('start',g,len(tasks),cfg['planned'],n,elapsed(),flush=True)
    with ProcessPoolExecutor(n,initializer=initializer) as prod,ProcessPoolExecutor(3,initializer=initializer) as readers:
        while issued<len(tasks) or pending or checking:
            while issued<len(tasks) and len(pending)<2*n and len(checking)<18 and now()<CUTOFF-timedelta(seconds=70):
                gate(2000000000)
                pending[prod.submit(transaction,tasks[issued])]=issued
                issued+=1
            if not (pending or checking):break
            ready,_=wait([*pending,*checking],timeout=10,return_when=FIRST_COMPLETED)
            for f in ready:
                if f in pending:
                    j=pending.pop(f)
                    ref,failures,wall=f.result()
                    meta[j]=dict(retries=failures,wall=wall)
                    checking[readers.submit(examine,tasks[j],ref)]=j
                else:
                    j=checking.pop(f)
                    r=summary[j]=dict(f.result(),**meta.pop(j))
                    a=r['audit']
                    assert a['task']==sig(tasks[j])
                    c.update(a.get('counts',{}))
                    c['unresolved']+=int('partial' in a)
                    c['retries']+=len(r['retries'])
                    if 'partial' not in a:c['physical']+=r['ref']['bytes']+native.paths(tasks[j])[0].stat().st_size
                    if first is None:first=time.perf_counter()-clock
            if c['battles']>=progress:
                print(g,len(summary),len(pending),len(checking),c['battles'],cfg['planned'],round(time.perf_counter()-clock,2),
                      c['unresolved'],c['retries'],shutil.disk_usage(ASSET).free,flush=True)
                progress+=threshold
    assert len(summary)==issued
    items=[summary[j] for j in range(issued)]
    end=time.perf_counter()-clock
    metrics=dict(total=c,workers=n,readers=3,scheduled=cfg['planned'],first=first,wall=end,elapsed=elapsed(),
               allocation=measure({})[1]['allocated']-before,full_s=sum(v['full_s'] for v in items),
               secondary_s=sum(v['read_s'] for v in items),native_s=sum(v['wall'] for v in items))
    print('end',metrics,flush=True)
    put5(done(g),dict(time=now().isoformat(),complete=issued==len(tasks),lock=pin(files(g)),metrics=metrics,items=items))
if __name__=='__main__':launch(sys.argv[1],int(sys.argv[2]))
