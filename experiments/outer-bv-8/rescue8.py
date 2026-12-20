"""Isolate a failed native process. Only retry a broken pipe with zero completed fights, same request."""
from bv import *
import active
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
def rerun(t):
    path=active.file
    active.file=lambda task:U/'recovery'/path(task).relative_to(U)
    try:return active.execute(t)
    finally:active.file=path
def original(f):
    x=load(f);indices=[]
    for i,(r,ref) in enumerate(zip(x['receipts'],x['refs'],strict=True)):
        if not r['passed'] and not r.get('blocked') and r['count']==0:
            v=load(U/ref[0])['failure']
            msg=v.get('trace','')
            if ('proc.stdin.' in msg and ('OSError: [Errno 22]' in msg or 'BrokenPipeError' in msg)):
                indices.append(i)
    return x,indices
def evidence(f):
    path=U/'recovery'/f.relative_to(U)
    if not path.exists():return load(f)
    x,ix=original(f);v=load(path)
    assert v['original']==digest(f) and v['indices']==ix and v['tasks']==x['tasks']
    for i in range(len(x['refs'])):
        if i in ix:
            assert x['receipts'][i]['task']==v['receipts'][i]['task']
            assert load(U/x['refs'][i][0])['task']==load(U/v['refs'][i][0])['task']
        else:assert v['refs'][i]==x['refs'][i] and v['receipts'][i]==x['receipts'][i]
    return v
def recover(f):
    x,ix=original(f)
    if not ix:return
    path=U/'recovery'/f.relative_to(U)
    if path.exists():return evidence(f)
    safe()
    begin=time.time();prior=[]
    with ProcessPoolExecutor(min(5,len(ix)),initializer=active.single.start) as gen,ProcessPoolExecutor(2,initializer=active.start_reader) as rev:
        tasks=[load(U/x['refs'][i][0])['task'] for i in ix]
        refs=list(gen.map(rerun,tasks))
        receipts=list(rev.map(active.replay,refs))
    for i,ref,r in zip(ix,refs,receipts,strict=True):
        prev=x['receipts'][i];prior.append(prev)
        assert prev['task']==r['task']
        x['refs'][i]=ref;x['receipts'][i]=r
    save(path,dict(x,original=digest(f),indices=ix,failed=prior,retry_wall=time.time()-begin,t=stamp()))
    print('recovery',f.name,len(ix),sum(r['passed'] for r in receipts),stamp(),flush=True)
    evidence(f)
def batch(phase,plans,workers=8,readers=2,size=190):
    start=time.time()
    with nullcontext():
        for p in plans:
            for j in range(0,len(p['tasks']),size):
                f=U/'single-blocks'/phase/f"{p['offset']:05d}-{j:05d}.gz"
                if f.exists():recover(f)
        # A fault burst that trips the chunk gate drains and replaces the entire worker pool.
        while True:
            try:
                active.batch(phase,plans,workers,readers,size)
            except ValueError as exc:
                if str(exc)!='check physical loader':raise
                error=True
            else:error=False
            retried=0
            for p in plans:
                for j in range(0,len(p['tasks']),size):
                    f=U/'single-blocks'/phase/f"{p['offset']:05d}-{j:05d}.gz"
                    if f.exists() and not (U/'recovery'/f.relative_to(U)).exists():
                        if original(f)[1]:recover(f);retried+=1
            if not error:break
            if not retried:raise RuntimeError('unrecovered loader failure')
    print('active with checks',phase,round(time.time()-start,1),flush=True)
