from engines import *
def pilot():
    native.guard(True)
    ac,base,g,h=setup();plan,pin=verified(base,g)
    assert not native.LOCK.exists()
    b=resume(plan,pin,g,h)
    assert b.cursor<=8
    t=time.perf_counter_ns()
    with ExitStack()as stack:
        ctx=context(stack,ac,g,h)
        for z in plan[b.cursor:8]:
            try:push(z,pin,g,h,b,run_one(ctx,(z,pin)))
            except Exception:
                record_failure('pilot',b.cursor)
                raise
    elapsed=time.perf_counter_ns()-t
    assert b.cursor==8
    with closing(g.Probe('g3'))as cold:
        losses=0;checked=0
        for z in reversed(plan[:8]):
            data=read(native.donor_file(z['index']));a=data['acquisition']
            assert a['verified']=='FULL' and a['cap']==192
            assert a['reached']==[m['k'] for m in native.read_piece(z,pin,g,h)]
            if a['loss'] is not None:
                assert a['loss']in a['reached'];losses+=1
            for r in data['rows']:
                f,=cold(seed=z['seed'],prefix=r['prefix']['prefix'],init=True)
                assert f==r['frame'] and g.sha(g.raw(f))==r['public'] and not h.protected(r)
                checked+=1
    s=dict(count=8,elapsed_ns=elapsed,replays=checked,losses=losses,cuts=b.cuts,free=guard()['free'])
    print(s)
    writeout('pilot.json',dict(s,registry=pin,pins=codepins(),pieces=[digest(native.donor_file(i))for i in range(8)],at=now()))
if __name__=='__main__':pilot()
