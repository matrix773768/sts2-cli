"""Deterministic blocks. An existing valid world is never launched again."""
from base_or import *
from concurrent.futures import ProcessPoolExecutor
import gc,traceback
def launch(role):
    global live
    import live_or as live
    live.setup(role)
def runone(job):
    role,s,k=job
    dest=U/role/f'{s}-{k}.gz'
    guard()
    t=time.perf_counter()
    try:
        if not dest.exists():
            a=live.play(role,s,k)
            save(dest,a)
        else:
            a=load(dest)
            assert a['verified'] and a['seed']==s and a['arm']==k
        return [s,k,digest(dest),dest.stat().st_size,time.perf_counter()-t,a['cpu'],a['od_ns']]
    except Exception:
        put(U/'incidents'/(str(time.time_ns())+'.json'),dict(args=job,error=traceback.format_exc()))
        raise
    finally:gc.collect(0)
def jobs(role):
    ids=load(U/'reservation.json')['roles']
    if role in ('control','parity','checked'):return [(role,s,'L') for s in ids['parity']]
    if role in ('pilot','measure'):
        assert (U/'parity.json').exists()
        src=ids['pilot']
    else:
        cfg=load(U/'lock.json')
        for k,h in cfg['code'].items():assert digest(D/k)==h,k
        assert cfg['table']==digest(U/'updated.json')
        src=cfg['seeds']
    out=[]
    for i,s in enumerate(src):
        a=ARMS[i%9:]+ARMS[:i%9]
        if (i//9)%2:a=a[::-1]
        if role=='reverse':
            if i not in cfg['reverse']:continue
            a=a[::-1]
        out.extend((role,s,k) for k in a)
    return out
def run(role):
    guard()
    record=U/(role+'.json')
    if record.exists():return
    start=time.perf_counter()
    todo=jobs(role)
    stamps=[]
    tail=0
    ends=U/'blocks'/role
    threads=4 if role in ('parity','control','checked') else 8
    print('start',role,len(todo),round(elapsed(),1),flush=True)
    save_path=U/'sessions'/f'{role}-{time.time_ns()}.json'
    put(save_path,dict(at=time.time(),workers=threads,order=todo,elapsed=elapsed()))
    block=72 if role=='confirm' else 36
    rows=[]
    with ProcessPoolExecutor(threads,initializer=launch,initargs=(role,)) as pool:
        for i in range(0,len(todo),block):
            p=ends/f'{i:04}.json'
            if p.exists():
                a=load(p)
            else:
                guard()
                if role in ('confirm','reverse') and remaining()<900+max(135,tail*1.7):
                    print('time reserve',elapsed(),flush=True)
                    break
                tick=time.perf_counter()
                v=list(pool.map(runone,todo[i:i+block]))
                span=time.perf_counter()-tick
                if i:tail=max(tail,span)
                a=dict(rows=v,span=span,elapsed=elapsed(),free=shutil.disk_usage(U).free)
                put(p,a)
            assert [(role,s,k) for s,k,*_ in a['rows']]==todo[i:i+block]
            rows+=a['rows']
            stamps.append([len(rows),a['span'],a['elapsed'],a['free']])
            print(role,stamps[-1],flush=True)
    put(record,dict(rows=rows,stamps=stamps,wall=time.perf_counter()-start,assigned=len(todo),workers=threads))
def main():
    with lock():
        for role in sys.argv[1:]:
            assert role in ('parity','control','checked','pilot','measure','confirm','reverse')
            run(role)
if __name__=='__main__':main()
