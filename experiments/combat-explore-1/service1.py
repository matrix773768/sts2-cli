from hub import *
import gc
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
WORKERS=8
def work():
    p=Z/'work'/f'{os.getpid()}-{time.time_ns()}';p.mkdir(parents=True);return p
def setup(refs):
    import arena,paired
    arena.runtime=work
    arena.setup(refs)
    gc.disable()
    if W in refs:assert arena.nv.LAB.ids[W]==WEIGHT['hash']
def runpool(seq,fn,init,args,workers=WORKERS,batch=48,late=False):
    start=time.perf_counter();out=[];times=[]
    with ProcessPoolExecutor(workers,initializer=init,initargs=args) as pool:
        for lo in range(0,len(seq),batch):
            safe(late)
            for v in pool.map(fn,seq[lo:lo+batch]):
                out.append(v)
                if len(out) in (1,workers,len(seq)) or len(out)%batch==0:
                    times.append([len(out),time.perf_counter()-start])
                    if len(out) in (1,workers,len(seq)) or len(out)%(batch*4)==0:
                        print(times[-1],len(seq),round(free()/1e9,3),flush=True)
    return out,dict(times=times,wall=time.perf_counter()-start,workers=workers)
def registry():return obj(Z/'registry.json.gz')
def locked():return read(Z/'lock.json')
def models(phase):
    cfg=read(Z/phase/'frozen.json')
    return {W:WEIGHT['ckpt'],**{k:v['ref'] for k,v in cfg['models'].items()}}
def first(w):
    return next((o for o in w['ov_fights'] if o['entry']['act']==2 and o['room'] in TIERS),None)
def pair_check(x,y):
    import arena
    a=x['world'];b=y['world']
    for milestone in ('boss1','act2_open','act2_ready'):assert a['act2_milestones'][milestone]==b['act2_milestones'][milestone]
    h=first(a);assert h==first(b)
    stop=h['step'] if h else len(a['tape'])
    assert a['tape'][:stop]==b['tape'][:stop]
    assert arena.nv.settled_contents(a,stop)==arena.nv.settled_contents(b,stop)
    if not h:assert a['tape']==b['tape'] and a['ov_end']==b['ov_end'] and x['status']==y['status']
    return stop
def valid(a,name):
    p=a['proof'];w=a['world'];r=a['result']
    assert a['verified'] and a['verification']=='FULL'
    assert p['actual'] and p['outside'] and a['seed']==w['world']
    assert r['arm']=='B2-NBC' and r['tape']==w['tape'] and not r['invalid']
    for k in ('b','c'):
        assert p['counts'].get(k+'_submitted',0)==p['counts'].get(k+'_passed',0)
        assert p['counts'].get(k+'_quotes',0)==len(r[k+'_receipts'])
    for k,v in a['lanes'].items():
        lane,act,g,typ=k.split('/')
        assert (lane==name)==(name!='P0' and act=='2' and g in TIERS)
    assert p['boundary']['end']==w['ov_end'] and p['boundary']['steps']==len(w['tape'])
    assert p['boundary']['milestones']==w['act2_milestones']
    return True
