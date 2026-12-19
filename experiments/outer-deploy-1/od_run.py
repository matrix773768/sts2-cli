"""Single producer and resumable per-world evidence under a shared lock."""
from od_build import *
from concurrent.futures import ProcessPoolExecutor
import gzip,orjson,msvcrt,ctypes,traceback,gc
ARMS='LSVMND'
def load(p):
    return orjson.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def save(p,x):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_name(p.name+'.'+str(time.time_ns())+'.part')
    raw=orjson.dumps(x,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    data=gzip.compress(raw,compresslevel=1,mtime=0)
    with tmp.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    assert not p.exists()
    tmp.rename(p)
    return len(data)
def guard(y=Y):
    check(y)
    p=(ctypes.c_ubyte*12)()
    assert ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p)) and p[0]==1,'power'
    assert not (y/'stop').exists()
def lock(y=Y):
    guard(y)
    handle=(y/'producer.lock').open('a+b')
    handle.seek(0)
    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
    return handle
def init(role):
    global live
    import od_live as live
    live.setup(role=='original',role not in ('original','parity'))
def core(a):
    w=a['world']
    return [w['tape'],w['settled'],w['ov_end'],w['act2_milestones'],w['ov_fights'],w['rows'],
            live.nv.without_times(w['search_log']),live.nv.without_times(a['result']['b_receipts']),
            live.nv.without_times(a['result']['c_receipts']),a['network'],a['lanes'],a['status'],a['proof']['counts']]
def one(args):
    role,s,arm=args
    t=time.perf_counter()
    guard()
    p=Y/role/f'{s}-{arm}.gz'
    try:
        if p.exists():
            a=load(p)
            assert a['od_arm']==arm and a['seed']==s and a['verified']
            return [s,arm,digest(p),p.stat().st_size,0,a['cpu'],0]
        a=live.play(s,arm)
        assert a['status'] in ('Death','Boss2Clear'),a['status']
        a['od_arm']=arm
        w=a['world']
        count=0
        if role in ('parity','reverse'):
            src=Y/('original' if role=='parity' else 'confirm')/p.name
            b=load(src)
            for j,(x,y) in enumerate(zip(core(a),core(b),strict=True)):
                assert x==y,(j,s,arm)
            if role=='reverse':
                assert w['od_entries']==b['world']['od_entries'] and b['model_requests']==a['model_requests']
        if role in ('reverse','parity','pilot'):
            for e in w['od_entries']:
                live.restore(w,e)
                count+=1
        size=save(p,a)
        return [s,arm,digest(p),size,round(time.perf_counter()-t,4),a['cpu'],count]
    except Exception:
        put(Y/'incidents'/(str(time.time_ns())+'.json'),dict(job=args,reason=traceback.format_exc()))
        raise
    finally:gc.collect(0)
def plan(role):
    v=load(Y/'reservation.json')['roles']
    if role in ('original','parity'):return [(role,s,'L') for s in v['parity']]
    if role=='pilot':
        assert (Y/'parity.json').exists()
        seeds=v['pilot'][:16]
    else:
        assert role in ('confirm','reverse')
        z=load(Y/'lock.json')
        assert z['n']==512 and z['seeds']==v['confirm'][:512]
        for name,h in z['source'].items():assert digest(D/name)==h,name
        seeds=z['seeds']
    out=[]
    for i,s in enumerate(seeds):
        order=ARMS[i%6:]+ARMS[:i%6]
        if (i//6)%2:order=order[::-1]
        if role=='reverse':
            if i not in z['sample']:continue
            order=order[::-1]
        out.extend((role,s,a) for a in order)
    return out
def run(role,workers=8):
    guard()
    if (Y/(role+'.json')).is_file():
        print('sealed',role)
        return
    jobs=plan(role)
    t=time.perf_counter()
    data=[]
    times=[]
    log=Y/'runs'/f'{role}-{time.time_ns()}'
    log.mkdir(parents=True)
    put(log/'start.json',dict(role=role,process=os.getpid(),jobs=jobs,t=time.time(),workers=workers))
    with ProcessPoolExecutor(workers,initializer=init,initargs=(role,)) as pool:
        block=24 if role=='pilot' else 48
        for i in range(0,len(jobs),block):
            guard()
            batch=jobs[i:i+block]
            stage=list(pool.map(one,batch))
            data.extend(stage)
            stamp=[len(data),round(time.perf_counter()-t,3),shutil.disk_usage(Y).free]
            times.append(stamp)
            put(log/f'{i:04d}.json',dict(stamp=stamp,rows=stage))
            print(role,stamp,len(jobs),sum(v[3] for v in data),flush=True)
    put(Y/(role+'.json'),dict(workers=workers,log=log.name,rows=data,times=times,wall=time.perf_counter()-t))
if __name__=='__main__':
    with lock():
        for name in sys.argv[1:]:run(name)
