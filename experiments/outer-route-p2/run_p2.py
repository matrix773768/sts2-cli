"""Bounded production for the frozen research entry. Keep all valid per-key receipts."""
from common_p2 import *
from concurrent.futures import ProcessPoolExecutor
import gc,traceback
def setup():
    global live
    import live_or as live,repair_or
    # Redirect disposable working files, never the frozen model and planner inputs.
    live.U=O
    live.guard=safe
    repair_or.launch('confirm')
    import planner_or
    assert planner_or.U==U
def play(seed):
    safe()
    dest=O/'confirm'/f'{seed}-P2.gz'
    tick=time.perf_counter()
    try:
        if dest.exists():
            a=load(dest)
        else:
            a=live.play('confirm',seed,'P2')
            save(dest,a)
        assert a['seed']==seed and a['arm']=='P2' and a['verified'] and a['verification']=='FULL'
        return [seed,'P2',digest(dest),dest.stat().st_size,time.perf_counter()-tick,a['cpu'],a['od_ns']]
    except Exception:
        put(O/'incidents'/f'{seed}-{time.time_ns()}.json',dict(seed=seed,error=traceback.format_exc()))
        raise
    finally:gc.collect(0)
def run():
    with mutex('producer'):
        safe()
        if (O/'confirm.json').exists():return
        cfg=verify_lock()
        tick=time.time()
        put(O/'sessions'/f'{time.time_ns()}.json',dict(start=tick,lock=digest(O/'lock.json')))
        print('starting',time.strftime('%T'),cfg['n'],flush=True)
        step=cfg['block'];rows=[]
        with ProcessPoolExecutor(cfg['workers'],initializer=setup) as pool:
            for i in range(0,cfg['n'],step):
                safe()
                p=O/'blocks'/f'{i:04d}.json'
                seeds=cfg['seeds'][i:i+step]
                if not p.exists():
                    t=time.time()
                    data=list(pool.map(play,seeds))
                    put(p,dict(rows=data,start=t,end=time.time(),free=safe()))
                block=load(p)
                assert [x[0] for x in block['rows']]==seeds
                rows.extend(block['rows'])
                print(len(rows),round(block['end']-block['start'],2),time.strftime('%T'),flush=True)
        put(O/'confirm.json',dict(rows=rows,wall=time.time()-tick,stop=time.time()))
def bounded(label):
    import watch_or
    watch_or.U=O
    watch_or.guard=safe
    start=time.time()
    watch_or.elapsed=lambda:time.time()-start
    watch_or.remaining=lambda:10800-watch_or.elapsed()
    watch_or.__file__=sys.argv[0]
    return watch_or.supervise([label])
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        run()
    else:sys.exit(bounded('confirm'))
