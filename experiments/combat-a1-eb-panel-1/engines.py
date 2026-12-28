"""Use the supplied unmodified producer. Record lifecycle evidence outside the entry."""
from sourceeb import *
from contextlib import ExitStack
from types import SimpleNamespace
import traceback
def record_failure(stage,i):
    writeout('faults/'+str(time.time_ns())+'.json',dict(stage=stage,index=i,at=now(),error=traceback.format_exc(),pins=codepins()))
def run_one(ctx,job):
    c,cfg,g,h,probe,host=ctx
    z,reg=job
    assert cfg==P_CONFIG and not native.LOCK.exists()
    guard()
    at=time.perf_counter_ns();log={}
    def full(seed,config):
        a=c.lab.full(seed,config)
        w=a['world'];fights=w['ov_fights']
        reached=[k for k,f in enumerate(fights) if f['entry']['act']==1 and f['room'] in panel.ROOMS]
        end=len(fights)-1 if w['status']=='Death' and len(fights)-1 in reached else None
        log.update(start_host=host.name,verified=a['verification'],reached=reached,loss=end,
                   cap=config['cap'],run_status=w['status'],version='0.113.0')
        return a
    wrapper=SimpleNamespace(lab=SimpleNamespace(full=full,encode=c.lab.encode),poentry=c.poentry)
    data=native.produce(wrapper,cfg,g,h,probe,z,reg)
    assert sorted([int(r['key'].split('_')[1])for r in data['rows']]+[r['k']for r in data['blocked']])==log['reached']
    data['acquisition']=dict(log,elapsed_ns=time.perf_counter_ns()-at)
    return data
def context(stack,ac,g,h):
    c,cfg,host=stack.enter_context(ac.human())
    return c,cfg,g,h,stack.enter_context(closing(g.Probe('g3'))),host
def push(z,pin,g,h,b,data):
    guard()
    assert not b.full() and data['index']==b.cursor==z['index']
    path=native.donor_file(b.cursor);assert not path.exists()
    write(path,data)
    b.add(b.cursor,native.read_piece(z,pin,g,h))
    if b.cursor<9 or b.cursor%16==0 or b.full() or len(b.take)>=760:
        print('donors',b.cursor,'slots',len(b.take),'min',min(b.filled.values()),'cuts',dict(b.cuts),flush=True)
def resume(plan,pin,g,h):
    b=panel.Balance(plan)
    for z in plan:
        if not native.donor_file(z['index']).exists():break
        assert not b.full()
        b.add(b.cursor,native.read_piece(z,pin,g,h))
    assert len(list((OUT/'acquired').glob('*.gz')))==b.cursor
    return b
def init_worker():
    global CTX
    from multiprocessing.util import Finalize
    ac,base,g,h=setup()
    stack=ExitStack();Finalize(None,stack.close,exitpriority=15)
    CTX=context(stack,ac,g,h)
def produce(job):
    return run_one(CTX,job)
