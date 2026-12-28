"""Avoid passing TREE-2's dynamically extended sys.path back through Windows spawn."""
from flow import *
# No historical path extensions here. Each spawned child imports the identical host from this state.
clean=list(sys.path)
def start():
    n=int(sys.argv[1]);assert 1<=n<=8
    ac,g,h,plan,pin=afterpilot()
    assert not native.LOCK.exists()
    b=resume(plan,pin,g,h)
    assert b.cursor>=8
    writeout('batches/'+str(time.time_ns())+'.json',dict(start=b.cursor,processes=n,at=now(),code=codepins(),registry=pin,
        change='v2 start spawn with pilot sys.path. v1 circular rp_worlds from combat-explore-0 during initializer, zero new worlds.'))
    sys.path[:]=clean
    start=time.monotonic()
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'),initializer=init_worker)as workers:
        while b.cursor<len(plan)and not b.full():
            guard()
            group=plan[b.cursor:b.cursor+min(n*6,necessary(b))]
            print('start',b.cursor,'batch',len(group),'elapsed',round(time.monotonic()-start),flush=True)
            try:
                for z,data in zip(group,workers.map(produce,((v,pin) for v in group)),strict=True):
                    push(z,pin,g,h,b,data)
            except Exception:
                record_failure('collection2',b.cursor)
                raise
    print('end',b.cursor,len(b.take),b.filled,b.cuts,flush=True)
if __name__=='__main__':start()
